import uuid
import json
import csv
import io
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Count, Sum, Avg, F, Q
from django.shortcuts import get_object_or_404

from .models import (
    CPSE, MaterialCategory, HarmonizedStandardCode,
    CPSEMaterialMaster, HarmonizationBatch, HarmonizationAuditLog
)
from .serializers import (
    CPSESerializer, MaterialCategorySerializer,
    HarmonizedStandardCodeSerializer, CPSEMaterialMasterSerializer,
    HarmonizationAuditLogSerializer, HarmonizationBatchSerializer
)
from .ai_engine import (
    MaterialNormalizer, AttributeExtractor,
    HarmonizationEngine, CrossCPSEClusterEngine, CrossCPSESavingsAnalyzer
)

class CPSEViewSet(viewsets.ModelViewSet):
    queryset = CPSE.objects.all().order_by('code')
    serializer_class = CPSESerializer


class MaterialCategoryViewSet(viewsets.ModelViewSet):
    queryset = MaterialCategory.objects.all().order_by('name')
    serializer_class = MaterialCategorySerializer


class HarmonizedStandardCodeViewSet(viewsets.ModelViewSet):
    queryset = HarmonizedStandardCode.objects.all().select_related('category').order_by('standard_code')
    serializer_class = HarmonizedStandardCodeSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get('category')
        search = self.request.query_params.get('search')
        if category:
            qs = qs.filter(category__code=category)
        if search:
            qs = qs.filter(
                Q(standard_code__icontains=search) |
                Q(standard_name__icontains=search) |
                Q(noun__icontains=search) |
                Q(modifier__icontains=search)
            )
        return qs

    @action(detail=True, methods=['get'], url_path='price-analysis')
    def price_analysis(self, request, pk=None):
        """Cross-CPSE price variance and savings analysis for this standard code"""
        standard_item = self.get_object()
        mapped_materials = CPSEMaterialMaster.objects.filter(
            harmonized_code=standard_item
        ).select_related('cpse')
        
        analysis = CrossCPSESavingsAnalyzer.analyze_material_savings(
            standard_item, list(mapped_materials)
        )
        return Response(analysis)


class CPSEMaterialMasterViewSet(viewsets.ModelViewSet):
    queryset = CPSEMaterialMaster.objects.all().select_related('cpse', 'category', 'harmonized_code').order_by('-updated_at')
    serializer_class = CPSEMaterialMasterSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        cpse_code = self.request.query_params.get('cpse')
        status_filter = self.request.query_params.get('status')
        category_code = self.request.query_params.get('category')
        search = self.request.query_params.get('search')
        has_variance = self.request.query_params.get('has_variance')

        if cpse_code:
            qs = qs.filter(cpse__code=cpse_code)
        if status_filter:
            qs = qs.filter(harmonization_status=status_filter)
        if category_code:
            qs = qs.filter(category__code=category_code)
        if search:
            qs = qs.filter(
                Q(local_material_code__icontains=search) |
                Q(local_description__icontains=search) |
                Q(clean_description__icontains=search) |
                Q(oem_part_no__icontains=search)
            )
        return qs

    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, pk=None):
        """Approve the AI recommended harmonization match"""
        material = self.get_object()
        user_name = request.data.get('user', 'Material Manager')
        comments = request.data.get('comments', 'Approved by authority')

        if not material.harmonized_code:
            return Response(
                {'error': 'No harmonized code assigned to approve. Run AI match or manual map first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        prev_status = material.harmonization_status
        material.harmonization_status = 'APPROVED'
        material.save()

        # Audit log
        HarmonizationAuditLog.objects.create(
            material=material,
            action='APPROVED',
            from_code=prev_status,
            to_code=material.harmonized_code.standard_code,
            confidence=material.confidence_score,
            performed_by=user_name,
            comment=comments
        )

        return Response({
            'message': f'Material {material.local_material_code} approved successfully.',
            'status': material.harmonization_status,
            'harmonized_code': material.harmonized_code.standard_code
        })

    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        """Reject the current AI recommendation and flag for review"""
        material = self.get_object()
        user_name = request.data.get('user', 'Material Manager')
        comments = request.data.get('comments', 'Rejected AI recommendation')

        prev_code = material.harmonized_code.standard_code if material.harmonized_code else 'None'
        material.harmonization_status = 'REJECTED'
        material.save()

        HarmonizationAuditLog.objects.create(
            material=material,
            action='REJECTED',
            from_code=prev_code,
            to_code='REJECTED',
            confidence=material.confidence_score,
            performed_by=user_name,
            comment=comments
        )

        return Response({
            'message': f'Material {material.local_material_code} rejected and flagged for manual taxonomy.',
            'status': material.harmonization_status
        })

    @action(detail=True, methods=['post'], url_path='manual-remap')
    def manual_remap(self, request, pk=None):
        """Manually override standard code mapping"""
        material = self.get_object()
        standard_code_str = request.data.get('standard_code')
        user_name = request.data.get('user', 'Material Manager')
        comments = request.data.get('comments', 'Manual override assigned')

        if not standard_code_str:
            return Response({'error': 'standard_code is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            std_obj = HarmonizedStandardCode.objects.get(standard_code=standard_code_str)
        except HarmonizedStandardCode.DoesNotExist:
            return Response({'error': f'Standard code {standard_code_str} not found.'}, status=status.HTTP_404_NOT_FOUND)

        prev_code = material.harmonized_code.standard_code if material.harmonized_code else 'None'
        material.harmonized_code = std_obj
        material.harmonization_status = 'MANUAL_OVERRIDE'
        material.confidence_score = 1.0
        material.ai_explanation = f"Manually mapped by {user_name}. Reason: {comments}"
        material.save()

        HarmonizationAuditLog.objects.create(
            material=material,
            action='MANUAL_OVERRIDE',
            from_code=prev_code,
            to_code=std_obj.standard_code,
            confidence=1.0,
            performed_by=user_name,
            comment=comments
        )

        return Response({
            'message': f'Material {material.local_material_code} mapped to {std_obj.standard_code}.',
            'status': material.harmonization_status,
            'standard_code': std_obj.standard_code,
            'standard_name': std_obj.standard_name
        })

    @action(detail=False, methods=['post'], url_path='harmonize-single')
    def harmonize_single(self, request):
        """Test/preview AI harmonization on an arbitrary text description"""
        description = request.data.get('description', '')
        if not description:
            return Response({'error': 'Description is required'}, status=status.HTTP_400_BAD_REQUEST)

        standards = list(HarmonizedStandardCode.objects.filter(is_active=True).select_related('category'))
        engine = HarmonizationEngine()
        engine.fit_standards(standards)
        
        result = engine.match_material(description)
        match_obj = result.get('match')
        
        return Response({
            'raw_description': description,
            'clean_description': result.get('clean_description'),
            'extracted_attributes': result.get('extracted_attributes'),
            'confidence_score': result.get('confidence'),
            'explanation': result.get('explanation'),
            'recommended_match': {
                'standard_code': match_obj.standard_code if match_obj else None,
                'standard_name': match_obj.standard_name if match_obj else None,
                'noun': match_obj.noun if match_obj else None,
                'modifier': match_obj.modifier if match_obj else None,
                'benchmark_price': float(match_obj.benchmark_unit_price) if match_obj else 0.0,
            } if match_obj else None,
            'alternatives': result.get('alternatives', [])
        })

    @action(detail=False, methods=['post'], url_path='batch-harmonize')
    def batch_harmonize(self, request):
        """Runs the AI Standardization Engine across all PENDING or unmapped CPSE materials"""
        cpse_code = request.data.get('cpse')
        auto_approve_threshold = float(request.data.get('auto_approve_threshold', 0.85))

        standards = list(HarmonizedStandardCode.objects.filter(is_active=True).select_related('category'))
        if not standards:
            return Response({'error': 'No standard codes available to harmonize against.'}, status=status.HTTP_400_BAD_REQUEST)

        engine = HarmonizationEngine()
        engine.fit_standards(standards)

        # Get items to process
        items_qs = CPSEMaterialMaster.objects.filter(
            Q(harmonization_status='PENDING') | Q(harmonization_status='REJECTED')
        )
        if cpse_code:
            items_qs = items_qs.filter(cpse__code=cpse_code)

        items_list = list(items_qs)
        if not items_list:
            return Response({'message': 'No pending materials found for harmonization.'})

        batch_id = f"BATCH-{uuid.uuid4().hex[:8].upper()}"
        auto_count = 0
        pending_review_count = 0
        total_confidence = 0.0

        for item in items_list:
            match_res = engine.match_material(item.local_description)
            matched_std = match_res.get('match')
            confidence = match_res.get('confidence', 0.0)
            clean_desc = match_res.get('clean_description', '')
            extracted = match_res.get('extracted_attributes', {})
            explanation = match_res.get('explanation', '')
            alts = match_res.get('alternatives', [])

            item.clean_description = clean_desc
            item.extracted_attributes = extracted
            item.confidence_score = confidence
            item.ai_explanation = explanation
            item.alternative_matches = alts

            if matched_std:
                item.harmonized_code = matched_std
                if confidence >= auto_approve_threshold:
                    item.harmonization_status = 'APPROVED'
                    auto_count += 1
                    action_name = 'AUTO_APPROVED'
                else:
                    item.harmonization_status = 'AI_RECOMMENDED'
                    pending_review_count += 1
                    action_name = 'AI_RECOMMENDED'
            else:
                item.harmonization_status = 'PENDING'
                pending_review_count += 1
                action_name = 'NO_MATCH'

            item.save()
            total_confidence += confidence

            HarmonizationAuditLog.objects.create(
                material=item,
                action=action_name,
                from_code='PENDING',
                to_code=matched_std.standard_code if matched_std else 'NONE',
                confidence=confidence,
                performed_by='AI Engine',
                comment=f"Batch {batch_id} execution"
            )

        avg_conf = round(total_confidence / len(items_list), 3) if items_list else 0.0

        batch_rec = HarmonizationBatch.objects.create(
            batch_id=batch_id,
            total_records=len(items_list),
            auto_harmonized=auto_count,
            pending_review=pending_review_count,
            avg_confidence=avg_conf,
            status='COMPLETED',
            notes=f"Auto-approved {auto_count} with threshold >= {auto_approve_threshold}"
        )

        return Response({
            'batch_id': batch_id,
            'total_processed': len(items_list),
            'auto_harmonized': auto_count,
            'pending_review': pending_review_count,
            'average_confidence': avg_conf,
            'message': 'AI Batch Harmonization finished successfully.'
        })

    @action(detail=False, methods=['post'], url_path='bulk-upload')
    def bulk_upload(self, request):
        """Bulk upload material catalog via JSON or CSV for a CPSE"""
        cpse_code = request.data.get('cpse_code')
        if not cpse_code:
            return Response({'error': 'cpse_code is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            cpse = CPSE.objects.get(code=cpse_code)
        except CPSE.DoesNotExist:
            return Response({'error': f'CPSE {cpse_code} not found'}, status=status.HTTP_404_NOT_FOUND)

        items_created = 0
        items_updated = 0

        # Check if CSV file uploaded
        if 'file' in request.FILES:
            csv_file = request.FILES['file']
            decoded_file = csv_file.read().decode('utf-8')
            io_string = io.StringIO(decoded_file)
            reader = csv.DictReader(io_string)
            data_rows = list(reader)
        elif 'materials' in request.data:
            data_rows = request.data.get('materials', [])
        else:
            return Response({'error': 'Provide either CSV file or "materials" JSON array'}, status=status.HTTP_400_BAD_REQUEST)

        for row in data_rows:
            mat_code = row.get('local_material_code') or row.get('material_code') or row.get('code')
            desc = row.get('local_description') or row.get('description') or row.get('desc')
            if not mat_code or not desc:
                continue

            unit_price = float(row.get('unit_price', 0.0) or 0.0)
            qty = int(row.get('annual_procurement_qty', 1) or 1)
            uom = row.get('local_uom', 'EA') or 'EA'
            oem_mfr = row.get('oem_manufacturer', '') or ''
            oem_part = row.get('oem_part_no', '') or ''

            obj, created = CPSEMaterialMaster.objects.update_or_create(
                cpse=cpse,
                local_material_code=mat_code,
                defaults={
                    'local_description': desc,
                    'local_uom': uom,
                    'unit_price': unit_price,
                    'annual_procurement_qty': qty,
                    'oem_manufacturer': oem_mfr,
                    'oem_part_no': oem_part,
                    'harmonization_status': 'PENDING'
                }
            )
            if created:
                items_created += 1
            else:
                items_updated += 1

        return Response({
            'cpse': cpse.code,
            'items_created': items_created,
            'items_updated': items_updated,
            'total_processed': items_created + items_updated,
            'message': 'Materials imported successfully.'
        })


class HarmonizationAuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HarmonizationAuditLog.objects.all().select_related('material', 'material__cpse').order_by('-timestamp')
    serializer_class = HarmonizationAuditLogSerializer


class AnalyticsAPIView(APIView):
    """Provides high-level executive and operational analytics for CPSE Material Harmonization"""

    def get(self, request):
        total_cpses = CPSE.objects.filter(is_active=True).count()
        total_materials = CPSEMaterialMaster.objects.count()
        total_standard_codes = HarmonizedStandardCode.objects.filter(is_active=True).count()

        approved_count = CPSEMaterialMaster.objects.filter(harmonization_status='APPROVED').count()
        ai_recommended_count = CPSEMaterialMaster.objects.filter(harmonization_status='AI_RECOMMENDED').count()
        pending_count = CPSEMaterialMaster.objects.filter(harmonization_status='PENDING').count()
        rejected_count = CPSEMaterialMaster.objects.filter(harmonization_status='REJECTED').count()
        manual_count = CPSEMaterialMaster.objects.filter(harmonization_status='MANUAL_OVERRIDE').count()

        harmonized_total = approved_count + manual_count
        harmonization_coverage_pct = round((harmonized_total / total_materials * 100), 1) if total_materials > 0 else 0.0

        total_annual_spend = CPSEMaterialMaster.objects.aggregate(total=Sum('annual_spend'))['total'] or 0.0

        # Calculate cross-CPSE aggregate savings potential across harmonized items
        standard_items = HarmonizedStandardCode.objects.filter(is_active=True).prefetch_related('cpse_materials', 'cpse_materials__cpse')
        total_potential_savings = 0.0
        top_savings_items = []

        for std in standard_items:
            mats = list(std.cpse_materials.all())
            if len(mats) > 0:
                analysis = CrossCPSESavingsAnalyzer.analyze_material_savings(std, mats)
                sav = analysis.get('potential_savings', 0.0)
                total_potential_savings += sav
                if sav > 0:
                    top_savings_items.append({
                        'standard_code': std.standard_code,
                        'standard_name': std.standard_name,
                        'category': std.category.name if std.category else '',
                        'cpse_count': analysis['total_cpse_count'],
                        'price_spread_percent': analysis['price_spread_percent'],
                        'min_price': analysis['min_price'],
                        'max_price': analysis['max_price'],
                        'potential_savings': sav,
                        'savings_percentage': analysis['savings_percentage']
                    })

        top_savings_items.sort(key=lambda x: x['potential_savings'], reverse=True)

        # CPSE Distribution
        cpse_stats = []
        for c in CPSE.objects.filter(is_active=True).annotate(
            mat_count=Count('materials'),
            total_spend=Sum('materials__annual_spend')
        ):
            c_mats = CPSEMaterialMaster.objects.filter(cpse=c)
            c_harm = c_mats.filter(harmonization_status__in=['APPROVED', 'MANUAL_OVERRIDE']).count()
            cpse_stats.append({
                'code': c.code,
                'name': c.name,
                'sector': c.sector,
                'total_materials': c.mat_count,
                'harmonized_materials': c_harm,
                'coverage_pct': round((c_harm / c.mat_count * 100), 1) if c.mat_count > 0 else 0.0,
                'annual_spend': float(c.total_spend or 0.0)
            })

        # Category Breakdown
        category_stats = []
        for cat in MaterialCategory.objects.annotate(
            mat_count=Count('cpse_materials'),
            total_spend=Sum('cpse_materials__annual_spend')
        ):
            category_stats.append({
                'code': cat.code,
                'name': cat.name,
                'count': cat.mat_count,
                'spend': float(cat.total_spend or 0.0)
            })

        return Response({
            'overview': {
                'total_cpses': total_cpses,
                'total_materials': total_materials,
                'total_standard_codes': total_standard_codes,
                'harmonized_count': harmonized_total,
                'harmonization_coverage_pct': harmonization_coverage_pct,
                'ai_recommended_count': ai_recommended_count,
                'pending_count': pending_count,
                'rejected_count': rejected_count,
                'total_annual_spend': float(total_annual_spend),
                'total_potential_savings': round(total_potential_savings, 2),
                'overall_savings_pct': round((total_potential_savings / float(total_annual_spend) * 100), 1) if total_annual_spend > 0 else 0.0
            },
            'status_breakdown': {
                'APPROVED': approved_count,
                'AI_RECOMMENDED': ai_recommended_count,
                'PENDING': pending_count,
                'REJECTED': rejected_count,
                'MANUAL_OVERRIDE': manual_count,
            },
            'cpse_stats': cpse_stats,
            'category_stats': category_stats,
            'top_savings_opportunities': top_savings_items[:10]
        })


class ClusterDiscoveryAPIView(APIView):
    """Discovers unmapped cross-CPSE duplicate clusters"""

    def get(self, request):
        unmapped = list(CPSEMaterialMaster.objects.filter(
            Q(harmonization_status__in=['PENDING', 'REJECTED']) | Q(harmonized_code__isnull=True)
        ).select_related('cpse'))

        if len(unmapped) < 2:
            return Response({
                'message': 'Not enough unmapped items to cluster.',
                'clusters': []
            })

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
                'total_annual_spend': round(total_spend, 2),
                'materials': [
                    {
                        'id': m.id,
                        'cpse_code': m.cpse.code,
                        'material_code': m.local_material_code,
                        'description': m.local_description,
                        'unit_price': float(m.unit_price),
                    }
                    for m in items
                ]
            })

        results.sort(key=lambda x: x['cross_enterprise_count'], reverse=True)

        return Response({
            'total_clusters': len(results),
            'total_clustered_items': sum([r['size'] for r in results]),
            'clusters': results
        })

