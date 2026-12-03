from django.contrib import admin
from .models import CPSE, MaterialCategory, HarmonizedStandardCode, CPSEMaterialMaster, HarmonizationBatch, HarmonizationAuditLog

@admin.register(CPSE)
class CPSEAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'sector', 'headquarters', 'is_active', 'created_at')
    search_fields = ('code', 'name', 'sector')
    list_filter = ('sector', 'is_active')

@admin.register(MaterialCategory)
class MaterialCategoryAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'unspsc_segment')
    search_fields = ('code', 'name')

@admin.register(HarmonizedStandardCode)
class HarmonizedStandardCodeAdmin(admin.ModelAdmin):
    list_display = ('standard_code', 'standard_name', 'category', 'noun', 'standard_uom', 'benchmark_unit_price', 'is_active')
    search_fields = ('standard_code', 'standard_name', 'noun', 'unspsc_code')
    list_filter = ('category', 'is_active')

@admin.register(CPSEMaterialMaster)
class CPSEMaterialMasterAdmin(admin.ModelAdmin):
    list_display = ('local_material_code', 'cpse', 'harmonized_code', 'harmonization_status', 'confidence_score', 'unit_price', 'annual_spend')
    search_fields = ('local_material_code', 'local_description', 'oem_part_no')
    list_filter = ('cpse', 'harmonization_status', 'category')
    readonly_fields = ('annual_spend', 'created_at', 'updated_at')

@admin.register(HarmonizationBatch)
class HarmonizationBatchAdmin(admin.ModelAdmin):
    list_display = ('batch_id', 'created_at', 'total_records', 'auto_harmonized', 'pending_review', 'avg_confidence', 'status')
    list_filter = ('status',)

@admin.register(HarmonizationAuditLog)
class HarmonizationAuditLogAdmin(admin.ModelAdmin):
    list_display = ('material', 'action', 'from_code', 'to_code', 'confidence', 'performed_by', 'timestamp')
    list_filter = ('action', 'performed_by')
