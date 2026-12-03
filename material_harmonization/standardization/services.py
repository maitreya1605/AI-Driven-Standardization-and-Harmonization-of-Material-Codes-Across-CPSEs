import re
from typing import Any, Dict, List, Optional
from django.db import transaction

from ai_engine.preprocessing import normalize_uom, preprocess_description
from ai_engine.specification_extractor import extract_specifications
from audit.services import log_audit_event
from materials.models import Material
from .models import NamingTemplate, StandardMaterial


def _format_standardized_description(
    *,
    raw_description: str,
    specs: Dict[str, Any],
    category: str = '',
) -> str:
    """
    Constructs a clean, standardized description from extracted specs and normalized tokens.
    Never invents missing technical specifications.
    """
    template = None
    if category:
        template = NamingTemplate.objects.filter(category__iexact=category, is_active=True).first()

    if template:
        # Fill only placeholders that exist in specs; omit missing ones cleanly
        tokens = []
        for part in template.template_pattern.split(','):
            rendered = part.strip()
            for key, val in specs.items():
                rendered = rendered.replace(f'{{{key}}}', str(val))
            # Remove unfulfilled placeholders
            rendered = re.sub(r'\{[a-zA-Z0-9_]+\}', '', rendered)
            rendered = re.sub(r'\s+', ' ', rendered).strip(' ,-')
            if rendered:
                tokens.append(rendered)
        if tokens:
            return ', '.join(tokens)

    # Rule-based Noun/Attribute formatter
    norm = preprocess_description(raw_description)
    # Remove dimension/grade tokens from base noun phrase so we format them cleanly
    base_words = []
    for w in norm.split():
        if re.match(r'^m\d+(?:x\d+)?$', w) or re.match(r'^\d+x\d+$', w) or w in ('mm', '304', '316', '316l'):
            continue
        base_words.append(w)

    base_phrase = ' '.join(base_words).title()
    # Clean duplicate material type if already in base_phrase
    parts = [base_phrase] if base_phrase else []

    if specs.get('grade'):
        parts.append(f"Grade {specs['grade']}")
    if specs.get('dimension'):
        dim = specs['dimension']
        if dim.upper().startswith('M'):
            dim = re.sub(r'[xX]', ' x ', dim) + ' mm'
        parts.append(dim)
    elif specs.get('diameter'):
        parts.append(specs['diameter'])
    if specs.get('pressure_rating'):
        parts.append(specs['pressure_rating'])
    if specs.get('voltage'):
        parts.append(specs['voltage'])
    if specs.get('power_rating'):
        parts.append(specs['power_rating'])
    if specs.get('standard_identifier'):
        parts.append(specs['standard_identifier'])

    return ', '.join([p for p in parts if p])


def generate_unique_common_code(category: str = '') -> str:
    prefix = re.sub(r'[^A-Z0-9]', '', (category or 'GEN').upper())[:3] or 'GEN'
    seq = StandardMaterial.objects.count() + 1
    while True:
        candidate = f"NAT-{prefix}-{seq:04d}"
        if not StandardMaterial.objects.filter(common_material_code=candidate).exists():
            return candidate
        seq += 1


@transaction.atomic
def generate_standard_proposal(
    *,
    material: Material,
    user: Any,
    category_override: str = '',
) -> Dict[str, Any]:
    specs = material.technical_specifications or extract_specifications(material.original_description)
    cat = category_override or material.category or 'General'

    # Validate against missing critical specifications if a NamingTemplate exists
    missing_attrs: List[str] = []
    template = NamingTemplate.objects.filter(category__iexact=cat, is_active=True).first()
    if template and template.required_attributes:
        missing_attrs = [attr for attr in template.required_attributes if attr not in specs]

    std_desc = _format_standardized_description(
        raw_description=material.original_description,
        specs=specs,
        category=cat,
    )
    common_code = generate_unique_common_code(cat)

    std_material = StandardMaterial.objects.create(
        common_material_code=common_code,
        standardized_description=std_desc,
        category=cat,
        subcategory=material.subcategory,
        material_attributes=specs,
        unit_of_measurement=normalize_uom(material.unit_of_measurement),
        status=StandardMaterial.Status.PENDING_APPROVAL,
    )

    log_audit_event(
        user=user,
        action='STANDARD_PROPOSAL_GENERATED',
        entity_type='StandardMaterial',
        entity_id=std_material.id,
        new_values={
            'common_material_code': common_code,
            'standardized_description': std_desc,
            'source_material_id': material.id,
            'missing_critical_attributes': missing_attrs,
        },
    )

    return {
        'standard_material': std_material,
        'missing_critical_attributes': missing_attrs,
    }


@transaction.atomic
def approve_standard_material(
    *, std_material: StandardMaterial, reviewer: Any, status_choice: str = 'APPROVED'
) -> StandardMaterial:
    old_status = std_material.status
    std_material.status = status_choice
    std_material.save(update_fields=['status', 'updated_at'])

    log_audit_event(
        user=reviewer,
        action=f'STANDARD_MATERIAL_{status_choice}',
        entity_type='StandardMaterial',
        entity_id=std_material.id,
        old_values={'status': old_status},
        new_values={'status': std_material.status},
    )
    return std_material

