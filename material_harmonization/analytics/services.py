from typing import Any, Dict, List
from django.db.models import Count, Q

from data_import.models import ImportJob
from deduplication.models import DuplicateCandidate
from harmonization.models import MaterialMapping
from materials.models import Material
from organizations.models import Organization
from standardization.models import StandardMaterial


def get_overview_analytics() -> Dict[str, Any]:
    total_orgs = Organization.objects.filter(is_active=True).count()
    total_materials = Material.objects.count()
    total_standard = StandardMaterial.objects.filter(
        status=StandardMaterial.Status.APPROVED
    ).count()

    harmonized_materials = MaterialMapping.objects.filter(
        is_active=True,
        approval_status=MaterialMapping.ApprovalStatus.APPROVED,
    ).values('material_id').distinct().count()

    harmonization_pct = (
        round((harmonized_materials / total_materials) * 100, 2)
        if total_materials > 0
        else 0.0
    )

    dup_total = DuplicateCandidate.objects.count()
    dup_approved = DuplicateCandidate.objects.filter(
        match_status=DuplicateCandidate.MatchStatus.APPROVED
    ).count()
    dup_rejected = DuplicateCandidate.objects.filter(
        match_status=DuplicateCandidate.MatchStatus.REJECTED
    ).count()
    dup_pending = DuplicateCandidate.objects.filter(
        match_status=DuplicateCandidate.MatchStatus.PENDING
    ).count()

    import_stats = {
        'total_jobs': ImportJob.objects.count(),
        'completed_jobs': ImportJob.objects.filter(status=ImportJob.Status.COMPLETED).count(),
        'failed_jobs': ImportJob.objects.filter(status=ImportJob.Status.FAILED).count(),
    }

    return {
        'total_organizations': total_orgs,
        'total_uploaded_materials': total_materials,
        'total_standardized_materials': total_standard,
        'harmonized_material_count': harmonized_materials,
        'harmonization_percentage': harmonization_pct,
        'potential_duplicate_count': dup_total,
        'approved_duplicate_count': dup_approved,
        'rejected_duplicate_count': dup_rejected,
        'pending_review_count': dup_pending,
        'import_job_statistics': import_stats,
    }


def get_organization_analytics() -> List[Dict[str, Any]]:
    orgs = Organization.objects.annotate(
        total_materials=Count('materials', distinct=True),
        harmonized_materials=Count(
            'materials__mappings',
            filter=Q(
                materials__mappings__is_active=True,
                materials__mappings__approval_status=MaterialMapping.ApprovalStatus.APPROVED,
            ),
            distinct=True,
        ),
        import_jobs_count=Count('import_jobs', distinct=True),
    ).order_by('organization_code')

    return [
        {
            'organization_id': o.id,
            'organization_code': o.organization_code,
            'name': o.name,
            'organization_type': o.organization_type,
            'total_materials': o.total_materials,
            'harmonized_materials': o.harmonized_materials,
            'harmonization_percentage': (
                round((o.harmonized_materials / o.total_materials) * 100, 2)
                if o.total_materials > 0
                else 0.0
            ),
            'import_jobs_count': o.import_jobs_count,
        }
        for o in orgs
    ]


def get_category_analytics() -> List[Dict[str, Any]]:
    cat_rows = (
        Material.objects.values('category')
        .annotate(material_count=Count('id'))
        .order_by('-material_count')
    )

    results = []
    for row in cat_rows:
        cat_name = row['category'] or 'Uncategorized'
        dup_count = DuplicateCandidate.objects.filter(
            Q(material_a__category=row['category']) | Q(material_b__category=row['category'])
        ).count()
        results.append({
            'category': cat_name,
            'material_count': row['material_count'],
            'duplicate_candidate_count': dup_count,
        })
    return results


def get_duplicate_analytics() -> Dict[str, Any]:
    by_status = list(
        DuplicateCandidate.objects.values('match_status').annotate(count=Count('id'))
    )
    by_tier = list(
        DuplicateCandidate.objects.values('confidence_tier').annotate(count=Count('id'))
    )
    return {
        'by_status': by_status,
        'by_confidence_tier': by_tier,
    }

