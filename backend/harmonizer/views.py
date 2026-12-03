import json
import csv
import io
import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Sum, Avg, Q
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST

from .models import (
    CPSE, MaterialCategory, HarmonizedStandardCode,
    CPSEMaterialMaster, HarmonizationBatch, HarmonizationAuditLog
)
from .ai_engine import (
    MaterialNormalizer, AttributeExtractor,
    HarmonizationEngine, CrossCPSEClusterEngine, CrossCPSESavingsAnalyzer
)

def dashboard_view(request):
    """Executive Dashboard with metrics, charts and savings insights"""
    total_cpses = CPSE.objects.filter(is_active=True).count()
    total_materials = CPSEMaterialMaster.objects.count()
    total_standard_codes = HarmonizedStandardCode.objects.filter(is_active=True).count()
    
    approved_count = CPSEMaterialMaster.objects.filter(harmonization_status__in=['APPROVED', 'MANUAL_OVERRIDE']).count()
    ai_recommended_count = CPSEMaterialMaster.objects.filter(harmonization_status='AI_RECOMMENDED').count()
    pending_count = CPSEMaterialMaster.objects.filter(harmonization_status='PENDING').count()
    rejected_count = CPSEMaterialMaster.objects.filter(harmonization_status='REJECTED').count()
    
    coverage_pct = round((approved_count / total_materials * 100), 1) if total_materials > 0 else 0.0
    total_spend = CPSEMaterialMaster.objects.aggregate(total=Sum('annual_spend'))['total'] or 0.0

    # Calculate Cross-CPSE savings
    standard_items = HarmonizedStandardCode.objects.filter(is_active=True).prefetch_related('cpse_materials', 'cpse_materials__cpse')
    total_potential_savings = 0.0
    savings_opportunities = []

    for std in standard_items:
        mats = list(std.cpse_materials.all())
        if len(mats) > 0:
            analysis = CrossCPSESavingsAnalyzer.analyze_material_savings(std, mats)
            sav = analysis.get('potential_savings', 0.0)
            total_potential_savings += sav
            if sav > 0:
                savings_opportunities.append(analysis)

    savings_opportunities.sort(key=lambda x: x['potential_savings'], reverse=True)

    # CPSE Stats for charts
    cpse_list = CPSE.objects.filter(is_active=True).annotate(
        mat_count=Count('materials'),
        total_spend=Sum('materials__annual_spend')
    )
    
    cpse_chart_labels = [c.code for c in cpse_list]
    cpse_chart_counts = [c.mat_count for c in cpse_list]
    cpse_chart_spends = [float(c.total_spend or 0.0) / 100000.0 for c in cpse_list] # in Lakhs INR

    # Category distribution
    categories = MaterialCategory.objects.annotate(
        mat_count=Count('cpse_materials')
    )
    cat_labels = [cat.name for cat in categories]
    cat_counts = [cat.mat_count for cat in categories]

    # Recent Audit Activities
    recent_activities = HarmonizationAuditLog.objects.select_related('material', 'material__cpse')[:8]

    context = {
        'total_cpses': total_cpses,
        'total_materials': total_materials,
        'total_standard_codes': total_standard_codes,
        'approved_count': approved_count,
        'ai_recommended_count': ai_recommended_count,
        'pending_count': pending_count,
        'rejected_count': rejected_count,
        'coverage_pct': coverage_pct,
        'total_spend': float(total_spend),
        'total_potential_savings': round(total_potential_savings, 2),
        'savings_percentage': round((total_potential_savings / float(total_spend) * 100), 1) if total_spend > 0 else 0.0,
        'savings_opportunities': savings_opportunities[:6],
        'cpse_chart_labels_json': json.dumps(cpse_chart_labels),
        'cpse_chart_counts_json': json.dumps(cpse_chart_counts),
        'cpse_chart_spends_json': json.dumps(cpse_chart_spends),
        'cat_labels_json': json.dumps(cat_labels),
        'cat_counts_json': json.dumps(cat_counts),
        'status_counts_json': json.dumps([approved_count, ai_recommended_count, pending_count, rejected_count]),
        'recent_activities': recent_activities,
    }
    return render(request, 'harmonizer/dashboard.html', context)


def workbench_view(request):
    """Harmonization Workbench with filtering, approval queue, and inline actions"""
    cpse_filter = request.GET.get('cpse', '')
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('q', '')

    queryset = CPSEMaterialMaster.objects.select_related('cpse', 'category', 'harmonized_code').order_by('-updated_at')

    if cpse_filter:
        queryset = queryset.filter(cpse__code=cpse_filter)
    if status_filter:
        queryset = queryset.filter(harmonization_status=status_filter)
    if search_query:
        queryset = queryset.filter(
            Q(local_material_code__icontains=search_query) |
            Q(local_description__icontains=search_query) |
            Q(clean_description__icontains=search_query) |
            Q(harmonized_code__standard_code__icontains=search_query)
        )

    paginator = Paginator(queryset, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    all_cpses = CPSE.objects.filter(is_active=True).order_by('code')
    standard_codes = HarmonizedStandardCode.objects.filter(is_active=True).order_by('standard_code')

    context = {
        'page_obj': page_obj,
        'all_cpses': all_cpses,
        'standard_codes': standard_codes,
        'selected_cpse': cpse_filter,
        'selected_status': status_filter,
        'search_query': search_query,
        'total_filtered': queryset.count(),
    }
    return render(request, 'harmonizer/workbench.html', context)


def material_detail_view(request, pk):
    """Detailed view for an individual CPSE material master item"""
    material = get_object_or_404(
        CPSEMaterialMaster.objects.select_related('cpse', 'category', 'harmonized_code'),
        pk=pk
    )
    audit_logs = material.audit_logs.all().order_by('-timestamp')
    standard_codes = HarmonizedStandardCode.objects.filter(is_active=True).order_by('standard_code')

    context = {
        'material': material,
        'audit_logs': audit_logs,
        'standard_codes': standard_codes,
    }
    return render(request, 'harmonizer/material_detail.html', context)


@require_POST
def approve_material_action(request, pk):
    """Approve AI suggested standard code"""
    material = get_object_or_404(CPSEMaterialMaster, pk=pk)
    if not material.harmonized_code:
        messages.error(request, f"Cannot approve {material.local_material_code}: No standard code linked.")
        return redirect(request.META.get('HTTP_REFERER', 'workbench'))

    material.harmonization_status = 'APPROVED'
    material.save()

    HarmonizationAuditLog.objects.create(
        material=material,
        action='APPROVED',
        from_code='AI_RECOMMENDED',
        to_code=material.harmonized_code.standard_code,
        confidence=material.confidence_score,
        performed_by=request.user.username if request.user.is_authenticated else 'CPSE Admin',
        comment="Approved via Workbench UI"
    )
    messages.success(request, f"Material {material.local_material_code} successfully harmonized and approved.")
    return redirect(request.META.get('HTTP_REFERER', 'workbench'))


@require_POST
def reject_material_action(request, pk):
    """Reject AI suggested standard code"""
    material = get_object_or_404(CPSEMaterialMaster, pk=pk)
    prev_code = material.harmonized_code.standard_code if material.harmonized_code else 'None'
    material.harmonization_status = 'REJECTED'
    material.save()

    HarmonizationAuditLog.objects.create(
        material=material,
        action='REJECTED',
        from_code=prev_code,
        to_code='REJECTED',
        confidence=material.confidence_score,
        performed_by=request.user.username if request.user.is_authenticated else 'CPSE Admin',
        comment="Flagged for manual taxonomy review"
    )
    messages.warning(request, f"Material {material.local_material_code} flagged as rejected.")
    return redirect(request.META.get('HTTP_REFERER', 'workbench'))


@require_POST
def remap_material_action(request, pk):
    """Manually assign standard code"""
    material = get_object_or_404(CPSEMaterialMaster, pk=pk)
    standard_code_id = request.POST.get('standard_code_id')
    std_obj = get_object_or_404(HarmonizedStandardCode, pk=standard_code_id)

    prev_code = material.harmonized_code.standard_code if material.harmonized_code else 'None'
    material.harmonized_code = std_obj
    material.harmonization_status = 'MANUAL_OVERRIDE'
    material.confidence_score = 1.0
    material.ai_explanation = "Manually assigned by enterprise material authority."
    material.save()

    HarmonizationAuditLog.objects.create(
        material=material,
        action='MANUAL_OVERRIDE',
        from_code=prev_code,
        to_code=std_obj.standard_code,
        confidence=1.0,
        performed_by=request.user.username if request.user.is_authenticated else 'CPSE Admin',
        comment="Manual mapping applied"
    )
    messages.success(request, f"Material {material.local_material_code} mapped to {std_obj.standard_code}.")
    return redirect(request.META.get('HTTP_REFERER', 'workbench'))


def standard_codes_view(request):
    """Master Harmonized Catalog taxonomy browser"""
    search_query = request.GET.get('q', '')
    cat_filter = request.GET.get('category', '')

    queryset = HarmonizedStandardCode.objects.filter(is_active=True).select_related('category').annotate(
        mapped_count=Count('cpse_materials')
    ).order_by('standard_code')

    if cat_filter:
        queryset = queryset.filter(category__code=cat_filter)
    if search_query:
        queryset = queryset.filter(
            Q(standard_code__icontains=search_query) |
            Q(standard_name__icontains=search_query) |
            Q(noun__icontains=search_query) |
            Q(unspsc_code__icontains=search_query)
        )

    paginator = Paginator(queryset, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = MaterialCategory.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'selected_category': cat_filter,
        'search_query': search_query,
        'total_count': queryset.count(),
    }
    return render(request, 'harmonizer/standard_codes.html', context)


def standard_code_detail_view(request, pk):
    """Detail view showing standard code, specifications, all mapped CPSEs, and cross-CPSE price arbitrage"""
    standard_code = get_object_or_404(
        HarmonizedStandardCode.objects.select_related('category'),
        pk=pk
    )
    mapped_materials = standard_code.cpse_materials.select_related('cpse').all()
    analysis = CrossCPSESavingsAnalyzer.analyze_material_savings(standard_code, list(mapped_materials))

    context = {
        'standard_code': standard_code,
        'mapped_materials': mapped_materials,
        'analysis': analysis,
    }
    return render(request, 'harmonizer/standard_code_detail.html', context)


def ai_tester_view(request):
    """Interactive AI playground for testing live material harmonization"""
    result = None
    input_text = ""

    if request.method == 'POST':
        input_text = request.POST.get('description', '').strip()
        if input_text:
            standards = list(HarmonizedStandardCode.objects.filter(is_active=True).select_related('category'))
            engine = HarmonizationEngine()
            engine.fit_standards(standards)
            result = engine.match_material(input_text)

    # Provide sample realistic CPSE queries for one-click testing
    sample_queries = [
        "HEX HD BLT SS316 M12X50 DIN 933",
        "PMP CNTRFGL 50 CUM/HR 15 KW 3PH 415V CI/SS",
        "BALL VLV 2 INCH 150# FLG WCB PTFE LEVER OP",
        "SPIRAL WOUND GSKT 4 INCH 300# SS316 GRAPHITE",
        "DEEP GROOVE BALL BEARING 6205 2RS SKF",
    ]

    context = {
        'input_text': input_text,
        'result': result,
        'sample_queries': sample_queries,
    }
    return render(request, 'harmonizer/ai_tester.html', context)


def cluster_discovery_view(request):
    """Discovers duplicate or similar raw materials across CPSEs without standard codes"""
    unmapped = list(CPSEMaterialMaster.objects.filter(
        Q(harmonization_status__in=['PENDING', 'REJECTED']) | Q(harmonized_code__isnull=True)
    ).select_related('cpse'))

    clusters_dict = CrossCPSEClusterEngine.cluster_materials(unmapped)
    results = []

    for cid, items in clusters_dict.items():
        cpses_involved = list(set([m.cpse.code for m in items]))
        total_qty = sum([m.annual_procurement_qty for m in items])
        total_spend = sum([float(m.annual_spend) for m in items])
        
        results.append({
            'cluster_id': cid + 1,
            'size': len(items),
            'cpses_involved': cpses_involved,
            'cross_enterprise_count': len(cpses_involved),
            'total_annual_qty': total_qty,
            'total_annual_spend': total_spend,
            'materials': items
        })

    results.sort(key=lambda x: x['cross_enterprise_count'], reverse=True)

    context = {
        'clusters': results,
        'total_clusters': len(results),
        'total_unmapped': len(unmapped),
    }
    return render(request, 'harmonizer/clusters.html', context)


def catalog_upload_view(request):
    """Allows uploading raw material catalogs via CSV or form for any CPSE"""
    all_cpses = CPSE.objects.filter(is_active=True).order_by('code')

    if request.method == 'POST':
        cpse_id = request.POST.get('cpse_id')
        cpse = get_object_or_404(CPSE, pk=cpse_id)

        if 'csv_file' in request.FILES:
            csv_file = request.FILES['csv_file']
            try:
                decoded = csv_file.read().decode('utf-8')
                reader = csv.DictReader(io.StringIO(decoded))
                created_count = 0
                for row in reader:
                    code = row.get('local_material_code') or row.get('code')
                    desc = row.get('local_description') or row.get('description')
                    if not code or not desc:
                        continue
                    price = float(row.get('unit_price', 0) or 0)
                    qty = int(row.get('annual_procurement_qty', 1) or 1)
                    uom = row.get('local_uom', 'EA') or 'EA'

                    CPSEMaterialMaster.objects.update_or_create(
                        cpse=cpse,
                        local_material_code=code,
                        defaults={
                            'local_description': desc,
                            'unit_price': price,
                            'annual_procurement_qty': qty,
                            'local_uom': uom,
                            'harmonization_status': 'PENDING'
                        }
                    )
                    created_count += 1
                messages.success(request, f"Successfully imported {created_count} material records for {cpse.code}!")
                return redirect('workbench')
            except Exception as e:
                messages.error(request, f"Error processing CSV file: {str(e)}")

    context = {
        'all_cpses': all_cpses
    }
    return render(request, 'harmonizer/catalog_upload.html', context)


@require_POST
def run_batch_harmonization_action(request):
    """Executes the AI standardization engine on all pending items"""
    standards = list(HarmonizedStandardCode.objects.filter(is_active=True).select_related('category'))
    if not standards:
        messages.error(request, "No master standard codes found in the system. Populate standard taxonomy first.")
        return redirect('dashboard')

    engine = HarmonizationEngine()
    engine.fit_standards(standards)

    pending_items = list(CPSEMaterialMaster.objects.filter(
        Q(harmonization_status='PENDING') | Q(harmonization_status='REJECTED')
    ))

    if not pending_items:
        messages.info(request, "All materials are already harmonized! No pending items to process.")
        return redirect('workbench')

    auto_count = 0
    recommended_count = 0

    for item in pending_items:
        res = engine.match_material(item.local_description)
        matched_std = res.get('match')
        conf = res.get('confidence', 0.0)

        item.clean_description = res.get('clean_description', '')
        item.extracted_attributes = res.get('extracted_attributes', {})
        item.confidence_score = conf
        item.ai_explanation = res.get('explanation', '')
        item.alternative_matches = res.get('alternatives', [])

        if matched_std:
            item.harmonized_code = matched_std
            if conf >= 0.82:
                item.harmonization_status = 'APPROVED'
                auto_count += 1
                act = 'AUTO_APPROVED'
            else:
                item.harmonization_status = 'AI_RECOMMENDED'
                recommended_count += 1
                act = 'AI_RECOMMENDED'
        else:
            item.harmonization_status = 'PENDING'
            act = 'NO_MATCH'

        item.save()

        HarmonizationAuditLog.objects.create(
            material=item,
            action=act,
            from_code='PENDING',
            to_code=matched_std.standard_code if matched_std else 'NONE',
            confidence=conf,
            performed_by='AI Engine',
            comment="One-click batch harmonization"
        )

    messages.success(
        request, 
        f"AI Harmonization Batch complete: {auto_count} auto-approved (>=82% confidence), {recommended_count} queued for review."
    )
    return redirect('workbench')


def audit_logs_view(request):
    """Compliance and governance audit trail"""
    logs = HarmonizationAuditLog.objects.select_related('material', 'material__cpse').order_by('-timestamp')
    paginator = Paginator(logs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'harmonizer/audit_logs.html', {'page_obj': page_obj})
