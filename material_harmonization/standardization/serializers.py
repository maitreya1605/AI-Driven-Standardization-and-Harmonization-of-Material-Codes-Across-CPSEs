from rest_framework import serializers
from .models import NamingTemplate, StandardMaterial


class NamingTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NamingTemplate
        fields = ['id', 'category', 'template_pattern', 'required_attributes', 'is_active', 'updated_at']


class StandardMaterialSerializer(serializers.ModelSerializer):
    mapped_count = serializers.IntegerField(source='material_mappings.count', read_only=True)

    class Meta:
        model = StandardMaterial
        fields = [
            'id',
            'common_material_code',
            'standardized_description',
            'category',
            'subcategory',
            'material_attributes',
            'unit_of_measurement',
            'status',
            'mapped_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'common_material_code', 'created_at', 'updated_at']


class GenerateStandardSerializer(serializers.Serializer):
    material_id = serializers.IntegerField()
    category = serializers.CharField(required=False, allow_blank=True, default='')

