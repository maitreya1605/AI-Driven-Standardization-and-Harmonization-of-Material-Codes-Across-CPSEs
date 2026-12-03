from typing import Any, List
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from audit.services import log_audit_event
from materials.models import Material
from standardization.models import StandardMaterial
from .models import MaterialMapping


@transaction.atomic
def create_harmonization_mappings(
    *,
    material_ids: List[int],
    standard_material: StandardMaterial,
    user: Any,
    confidence_score: float = 1.0,
    matching_method: str = MaterialMapping.MatchingMethod.MANUAL,
    approve_immediately: bool = False,
    replace_existing: bool = True,
) -> List[MaterialMapping]:
    """
    Maps one or more original CPSE Materials to a common StandardMaterial inside a DB transaction.
    Preserves mapping history by marking superseded mappings is_active=False.
    """
    if approve_immediately and not user.is_reviewer_or_above:
        raise ValidationError('Only reviewers or admins can approve harmonization mappings.')

    created_mappings: List[MaterialMapping] = []
    materials = list(Material.objects.filter(id__in=material_ids))
    if len(materials) != len(set(material_ids)):
        raise ValidationError('One or more material IDs do not exist.')

    for mat in materials:
        existing_active = MaterialMapping.objects.filter(material=mat, is_active=True).first()
        if existing_active:
            if not replace_existing:
                raise ValidationError(
                    f"Material '{mat.original_material_code}' already has an active mapping."
                )
            existing_active.is_active = False
            existing_active.save(update_fields=['is_active'])

        approval_status = (
            MaterialMapping.ApprovalStatus.APPROVED
            if approve_immediately
            else MaterialMapping.ApprovalStatus.PENDING
        )
        mapping = MaterialMapping.objects.create(
            material=mat,
            standard_material=standard_material,
            confidence_score=confidence_score,
            matching_method=matching_method,
            approval_status=approval_status,
            is_active=True,
            approved_by=user if approve_immediately else None,
            approved_at=timezone.now() if approve_immediately else None,
        )
        created_mappings.append(mapping)

        log_audit_event(
            user=user,
            action='MATERIAL_MAPPED',
            entity_type='MaterialMapping',
            entity_id=mapping.id,
            new_values={
                'material_id': mat.id,
                'original_material_code': mat.original_material_code,
                'common_material_code': standard_material.common_material_code,
                'approval_status': approval_status,
            },
        )

    return created_mappings

