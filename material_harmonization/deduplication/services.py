from typing import Any, Dict, Optional
from django.db import transaction
from django.utils import timezone

from ai_engine.matching_pipeline import MatchingPipeline
from audit.services import log_audit_event
from materials.models import Material
from .models import DuplicateCandidate


@transaction.atomic
def run_deduplication_pipeline(*, user: Any, cross_org_only: bool = True) -> Dict[str, Any]:
    """Runs the AI matching pipeline across materials and stores new DuplicateCandidate pairs."""
    materials = list(Material.objects.select_related('organization').all())
    pipeline = MatchingPipeline()
    detected = pipeline.detect_candidates(materials, cross_org_only=cross_org_only)

    created_count = 0
    for item in detected:
        _, created = DuplicateCandidate.objects.get_or_create(
            material_a_id=item['material_a_id'],
            material_b_id=item['material_b_id'],
            defaults={
                'semantic_similarity': item['semantic_similarity'],
                'specification_similarity': item['specification_similarity'],
                'category_similarity': item['category_similarity'],
                'overall_score': item['overall_score'],
                'mismatch_reasons': item['mismatch_reasons'],
                'confidence_tier': item['confidence_tier'],
            },
        )
        if created:
            created_count += 1

    log_audit_event(
        user=user,
        action='DEDUPLICATION_RUN',
        entity_type='DuplicateCandidate',
        entity_id='BATCH',
        new_values={'materials_analyzed': len(materials), 'new_candidates': created_count},
    )
    return {
        'materials_analyzed': len(materials),
        'total_detected': len(detected),
        'new_candidates_created': created_count,
    }


@transaction.atomic
def approve_duplicate_candidate(*, candidate: DuplicateCandidate, reviewer: Any) -> DuplicateCandidate:
    old_status = candidate.match_status
    candidate.match_status = DuplicateCandidate.MatchStatus.APPROVED
    candidate.reviewed_by = reviewer
    candidate.reviewed_at = timezone.now()
    candidate.save()

    log_audit_event(
        user=reviewer,
        action='DUPLICATE_APPROVED',
        entity_type='DuplicateCandidate',
        entity_id=candidate.id,
        old_values={'match_status': old_status},
        new_values={
            'match_status': candidate.match_status,
            'material_a_id': candidate.material_a_id,
            'material_b_id': candidate.material_b_id,
        },
    )
    return candidate


@transaction.atomic
def reject_duplicate_candidate(
    *, candidate: DuplicateCandidate, reviewer: Any, reason: Optional[str] = None
) -> DuplicateCandidate:
    old_status = candidate.match_status
    candidate.match_status = DuplicateCandidate.MatchStatus.REJECTED
    candidate.reviewed_by = reviewer
    candidate.reviewed_at = timezone.now()
    if reason:
        reasons = list(candidate.mismatch_reasons or [])
        reasons.append(f"Reviewer note: {reason}")
        candidate.mismatch_reasons = reasons
    candidate.save()

    log_audit_event(
        user=reviewer,
        action='DUPLICATE_REJECTED',
        entity_type='DuplicateCandidate',
        entity_id=candidate.id,
        old_values={'match_status': old_status},
        new_values={'match_status': candidate.match_status, 'reason': reason or ''},
    )
    return candidate

