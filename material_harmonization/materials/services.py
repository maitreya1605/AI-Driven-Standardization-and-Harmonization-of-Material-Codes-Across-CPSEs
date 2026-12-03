from typing import Any, Dict
from django.db import transaction

from ai_engine.preprocessing import normalize_uom, preprocess_description
from ai_engine.specification_extractor import extract_specifications
from audit.services import log_audit_event
from .models import Material


@transaction.atomic
def create_material_record(*, validated_data: Dict[str, Any], user: Any) -> Material:
    """Creates a Material record with AI normalization, spec extraction, and audit logging."""
    desc = validated_data['original_description']
    normalized = preprocess_description(desc)
    extracted_specs = extract_specifications(desc)
    merged_specs = {**extracted_specs, **(validated_data.get('technical_specifications') or {})}

    validated_data['normalized_description'] = normalized
    validated_data['technical_specifications'] = merged_specs
    validated_data['unit_of_measurement'] = normalize_uom(
        validated_data.get('unit_of_measurement', 'EA')
    )

    material = Material.objects.create(**validated_data)

    log_audit_event(
        user=user,
        action='MATERIAL_CREATED',
        entity_type='Material',
        entity_id=material.id,
        new_values={
            'organization': material.organization_id,
            'original_material_code': material.original_material_code,
            'normalized_description': material.normalized_description,
        },
    )
    return material


@transaction.atomic
def update_material_record(
    *, instance: Material, validated_data: Dict[str, Any], user: Any
) -> Material:
    old_values = {
        'original_description': instance.original_description,
        'category': instance.category,
        'unit_of_measurement': instance.unit_of_measurement,
    }

    for attr, val in validated_data.items():
        setattr(instance, attr, val)

    if 'original_description' in validated_data:
        instance.normalized_description = preprocess_description(instance.original_description)
        extracted = extract_specifications(instance.original_description)
        instance.technical_specifications = {**extracted, **(instance.technical_specifications or {})}

    if 'unit_of_measurement' in validated_data:
        instance.unit_of_measurement = normalize_uom(instance.unit_of_measurement)

    instance.save()

    log_audit_event(
        user=user,
        action='MATERIAL_UPDATED',
        entity_type='Material',
        entity_id=instance.id,
        old_values=old_values,
        new_values={
            'original_description': instance.original_description,
            'normalized_description': instance.normalized_description,
            'category': instance.category,
        },
    )
    return instance


@transaction.atomic
def delete_material_record(*, instance: Material, user: Any) -> None:
    mat_id = instance.id
    old_values = {
        'organization': instance.organization_id,
        'original_material_code': instance.original_material_code,
    }
    instance.delete()
    log_audit_event(
        user=user,
        action='MATERIAL_DELETED',
        entity_type='Material',
        entity_id=mat_id,
        old_values=old_values,
    )

