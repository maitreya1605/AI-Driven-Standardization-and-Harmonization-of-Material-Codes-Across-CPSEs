import json
import os
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from analytics.services import (
    get_category_analytics,
    get_duplicate_analytics,
    get_organization_analytics,
    get_overview_analytics,
)
from audit.models import AuditLog
from data_import.models import ImportJob
from data_import.services import process_import_job
from deduplication.models import DuplicateCandidate
from deduplication.services import (
    approve_duplicate_candidate,
    reject_duplicate_candidate,
    run_deduplication_pipeline,
)
from harmonization.models import MaterialMapping
from harmonization.services import create_harmonization_mappings
from materials.models import Material
from materials.services import create_material_record, delete_material_record
from organizations.models import Organization
from standardization.models import StandardMaterial
from standardization.services import approve_standard_material, generate_standard_proposal


def login_view(request):
    if request.user.is_authenticated:
        return redirect('portal-dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect(request.GET.get('next') or 'portal-dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'portal/login.html')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('portal-login')


@login_required
def dashboard_view(request):
    overview = get_overview_analytics()
    org_stats = get_organization_analytics()
    cat_stats = get_category_analytics()
    dup_stats = get_duplicate_analytics()

    context = {
        'overview': overview,
        'org_stats': org_stats,
        'cat_stats': cat_stats,
        'dup_stats': dup_stats,
        'org_labels_json': json.dumps([o['organization_code'] for o in org_stats]),
        'org_totals_json': json.dumps([o['total_materials'] for o in org_stats]),
        'org_harmonized_json': json.dumps([o['harmonized_materials'] for o in org_stats]),
        'dup_pie_json': json.dumps([
            overview['pending_review_count'],
            overview['approved_duplicate_count'],
            overview['rejected_duplicate_count'],
        ]),
    }
    return render(request, 'portal/dashboard.html', context)


@login_required
def materials_view(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            org_id = request.POST.get('organization_id') or request.user.organization_id
            if not org_id:
                messages.error(request, 'Organization is required.')
                return redirect('portal-materials')
            org = get_object_or_404(Organization, pk=org_id)
            if not request.user.is_superadmin and request.user.organization_id != org.id:
                messages.error(request, 'Cannot add materials for another organization.')
                return redirect('portal-materials')
            try:
                create_material_record(
                    validated_data={
                        'organization': org,
                        'original_material_code': request.POST.get('original_material_code', '').strip(),
                        'original_description': request.POST.get('original_description', '').strip(),
                        'category': request.POST.get('category', '').strip(),
                        'unit_of_measurement': request.POST.get('unit_of_measurement', 'EA').strip(),
                    },
                    user=request.user,
                )
                messages.success(request, 'Material added with AI normalization and spec extraction.')
            except Exception as exc:
                messages.error(request, f'Failed to create material: {exc}')
            return redirect('portal-materials')

    qs = Material.objects.select_related('organization').all()
    if not request.user.is_superadmin and request.user.role != 'REVIEWER':
        if request.user.organization_id:
            qs = qs.filter(organization_id=request.user.organization_id)
        else:
            qs = qs.none()

    q = request.GET.get('q', '').strip()
    org_filter = request.GET.get('organization', '').strip()
    if q:
        qs = qs.filter(
            Q(original_material_code__icontains=q)
            | Q(original_description__icontains=q)
            | Q(normalized_description__icontains=q)
        )
    if org_filter:
        qs = qs.filter(organization_id=org_filter)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    orgs = Organization.objects.all() if request.user.is_superadmin else Organization.objects.filter(
        id=request.user.organization_id
    )

    return render(request, 'portal/materials.html', {
        'page_obj': page_obj,
        'orgs': orgs,
        'q': q,
        'selected_org': org_filter,
        'total_count': qs.count(),
    })


@login_required
@require_POST
def material_delete_action(request, pk):
    mat = get_object_or_404(Material, pk=pk)
    if not request.user.is_superadmin and request.user.organization_id != mat.organization_id:
        messages.error(request, 'Not authorized.')
        return redirect('portal-materials')
    delete_material_record(instance=mat, user=request.user)
    messages.info(request, f'Deleted material {mat.original_material_code}.')
    return redirect('portal-materials')


@login_required
@require_POST
def material_generate_standard_action(request, pk):
    mat = get_object_or_404(Material, pk=pk)
    res = generate_standard_proposal(material=mat, user=request.user, category_override=mat.category)
    std = res['standard_material']
    messages.success(request, f'Generated Standard Proposal {std.common_material_code}: {std.standardized_description}')
    return redirect('portal-standardization')


@login_required
def duplicates_view(request):
    status_filter = request.GET.get('status', 'PENDING')
    qs = DuplicateCandidate.objects.select_related(
        'material_a', 'material_a__organization',
        'material_b', 'material_b__organization',
        'reviewed_by',
    ).all()
    if status_filter:
        qs = qs.filter(match_status=status_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'portal/duplicates.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
    })


@login_required
@require_POST
def run_deduplication_action(request):
    if not request.user.is_reviewer_or_above:
        messages.error(request, 'Only Reviewers, Admins, or Superadmins can run deduplication.')
        return redirect(request.META.get('HTTP_REFERER', 'portal-dashboard'))
    res = run_deduplication_pipeline(user=request.user, cross_org_only=True)
    messages.success(
        request,
        f"Deduplication complete: analyzed {res['materials_analyzed']} materials, created {res['new_candidates_created']} candidates.",
    )
    return redirect('portal-duplicates')


@login_required
@require_POST
def approve_duplicate_action(request, pk):
    if not request.user.is_reviewer_or_above:
        messages.error(request, 'Only Reviewers or Admins can approve duplicates.')
        return redirect('portal-duplicates')
    cand = get_object_or_404(DuplicateCandidate, pk=pk)
    approve_duplicate_candidate(candidate=cand, reviewer=request.user)
    messages.success(request, f'Approved duplicate candidate #{cand.id}.')
    return redirect('portal-duplicates')


@login_required
@require_POST
def reject_duplicate_action(request, pk):
    if not request.user.is_reviewer_or_above:
        messages.error(request, 'Only Reviewers or Admins can reject duplicates.')
        return redirect('portal-duplicates')
    cand = get_object_or_404(DuplicateCandidate, pk=pk)
    reason = request.POST.get('reason', 'Rejected via portal UI')
    reject_duplicate_candidate(candidate=cand, reviewer=request.user, reason=reason)
    messages.info(request, f'Rejected duplicate candidate #{cand.id}.')
    return redirect('portal-duplicates')


@login_required
def standardization_view(request):
    if request.method == 'POST' and request.POST.get('action') == 'map':
        if not request.user.is_reviewer_or_above:
            messages.error(request, 'Only Reviewers or Admins can create harmonization mappings.')
            return redirect('portal-standardization')
        std_id = request.POST.get('standard_material_id')
        mat_ids = [int(x) for x in request.POST.getlist('material_ids') if x.isdigit()]
        std_mat = get_object_or_404(StandardMaterial, pk=std_id)
        try:
            create_harmonization_mappings(
                material_ids=mat_ids,
                standard_material=std_mat,
                user=request.user,
                approve_immediately=True,
            )
            messages.success(request, f'Harmonized {len(mat_ids)} materials to {std_mat.common_material_code}.')
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages))
        return redirect('portal-standardization')

    standards = StandardMaterial.objects.all().order_by('-created_at')
    mappings = MaterialMapping.objects.select_related(
        'material', 'material__organization', 'standard_material'
    ).filter(is_active=True)
    materials = Material.objects.select_related('organization').all()[:100]

    return render(request, 'portal/standardization.html', {
        'standards': standards,
        'mappings': mappings,
        'materials': materials,
    })


@login_required
@require_POST
def approve_standard_action(request, pk):
    if not request.user.is_reviewer_or_above:
        messages.error(request, 'Only Reviewers or Admins can approve standard materials.')
        return redirect('portal-standardization')
    std_mat = get_object_or_404(StandardMaterial, pk=pk)
    approve_standard_material(std_material=std_mat, reviewer=request.user)
    messages.success(request, f'Approved {std_mat.common_material_code}.')
    return redirect('portal-standardization')


@login_required
def import_view(request):
    orgs = Organization.objects.all() if request.user.is_superadmin else Organization.objects.filter(
        id=request.user.organization_id
    )
    if request.method == 'POST' and request.FILES.get('file'):
        uploaded = request.FILES['file']
        org_id = request.POST.get('organization_id') or request.user.organization_id
        org = get_object_or_404(Organization, pk=org_id)
        if not request.user.is_superadmin and request.user.organization_id != org.id:
            messages.error(request, 'Not authorized to import for this organization.')
            return redirect('portal-import')

        ext = os.path.splitext(uploaded.name)[1].lower()
        if ext not in ('.csv', '.xlsx', '.xls'):
            messages.error(request, f'Unsupported file extension: {ext}')
            return redirect('portal-import')

        col_map = {}
        raw_map = request.POST.get('column_mapping', '').strip()
        if raw_map:
            try:
                col_map = json.loads(raw_map)
            except json.JSONDecodeError:
                messages.error(request, 'Invalid JSON in column mapping.')
                return redirect('portal-import')

        ftype = (
            ImportJob.FileType.CSV if ext == '.csv'
            else ImportJob.FileType.XLSX if ext == '.xlsx'
            else ImportJob.FileType.XLS
        )
        job = ImportJob.objects.create(
            organization=org,
            uploaded_file=uploaded,
            file_type=ftype,
            column_mapping=col_map,
            created_by=request.user,
        )
        process_import_job(job)
        messages.success(
            request,
            f'Import Job #{job.id} {job.status}: {job.successful_rows} succeeded, {job.failed_rows} failed.',
        )
        return redirect('portal-import')

    jobs = ImportJob.objects.select_related('organization').all()
    if not request.user.is_superadmin and request.user.role != 'REVIEWER':
        jobs = jobs.filter(organization_id=request.user.organization_id)

    return render(request, 'portal/import.html', {'orgs': orgs, 'jobs': jobs[:25]})


@login_required
def audit_view(request):
    if not request.user.is_reviewer_or_above:
        messages.error(request, 'Reviewer or Admin role required to view audit logs.')
        return redirect('portal-dashboard')
    logs = AuditLog.objects.select_related('user').all()
    paginator = Paginator(logs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'portal/audit.html', {'page_obj': page_obj})

