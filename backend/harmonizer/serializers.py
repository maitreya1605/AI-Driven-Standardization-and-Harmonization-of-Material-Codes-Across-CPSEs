from rest_framework import serializers
from .models import CPSE, MaterialCategory, HarmonizedStandardCode, CPSEMaterialMaster, HarmonizationBatch, HarmonizationAuditLog

class CPSESerializer(serializers.ModelSerializer):
    material_count = serializers.IntegerField(source='materials.count', read_only=True)

    class Meta:
        model = CPSE
        fields = ['id', 'code', 'name', 'sector', 'headquarters', 'contact_email', 'is_active', 'material_count', 'created_at']


class MaterialCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialCategory
        fields = ['id', 'code', 'name', 'description', 'unspsc_segment', 'standard_attributes']


class HarmonizedStandardCodeSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_code = serializers.CharField(source='category.code', read_only=True)
    mapped_cpse_count = serializers.IntegerField(source='cpse_materials.count', read_only=True)

    class Meta:
        model = HarmonizedStandardCode
        fields = [
            'id', 'standard_code', 'unspsc_code', 'standard_name',
            'noun', 'modifier', 'category', 'category_name', 'category_code',
            'standard_uom', 'specifications', 'benchmark_unit_price',
            'is_active', 'mapped_cpse_count', 'created_at'
        ]


class CPSEMaterialMasterSerializer(serializers.ModelSerializer):
    cpse_code = serializers.CharField(source='cpse.code', read_only=True)
    cpse_name = serializers.CharField(source='cpse.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True, default='')
    harmonized_code_str = serializers.CharField(source='harmonized_code.standard_code', read_only=True, default=None)
    harmonized_name_str = serializers.CharField(source='harmonized_code.standard_name', read_only=True, default=None)
    benchmark_price = serializers.DecimalField(source='harmonized_code.benchmark_unit_price', max_digits=12, decimal_places=2, read_only=True, default=0.00)
    price_variance = serializers.FloatField(read_only=True)
    price_variance_percentage = serializers.FloatField(read_only=True)

    class Meta:
        model = CPSEMaterialMaster
        fields = [
            'id', 'cpse', 'cpse_code', 'cpse_name',
            'local_material_code', 'local_description', 'clean_description',
            'category', 'category_name', 'local_uom',
            'unit_price', 'annual_procurement_qty', 'annual_spend',
            'oem_manufacturer', 'oem_part_no', 'extracted_attributes',
            'harmonized_code', 'harmonized_code_str', 'harmonized_name_str', 'benchmark_price',
            'harmonization_status', 'confidence_score', 'ai_explanation',
            'alternative_matches', 'cluster_id',
            'price_variance', 'price_variance_percentage',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['annual_spend', 'created_at', 'updated_at']


class HarmonizationAuditLogSerializer(serializers.ModelSerializer):
    material_code = serializers.CharField(source='material.local_material_code', read_only=True)
    cpse_code = serializers.CharField(source='material.cpse.code', read_only=True)

    class Meta:
        model = HarmonizationAuditLog
        fields = [
            'id', 'material', 'material_code', 'cpse_code',
            'action', 'from_code', 'to_code', 'confidence',
            'performed_by', 'comment', 'timestamp'
        ]


class HarmonizationBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = HarmonizationBatch
        fields = '__all__'

