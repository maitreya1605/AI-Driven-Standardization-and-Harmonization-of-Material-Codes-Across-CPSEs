from rest_framework import serializers
from .models import MaterialMapping


class MaterialMappingSerializer(serializers.ModelSerializer):
    original_material_code = serializers.CharField(
        source='material.original_material_code', read_only=True
    )
    original_description = serializers.CharField(
        source='material.original_description', read_only=True
    )
    organization_code = serializers.CharField(
        source='material.organization.organization_code', read_only=True
    )
    common_material_code = serializers.CharField(
        source='standard_material.common_material_code', read_only=True
    )
    standardized_description = serializers.CharField(
        source='standard_material.standardized_description', read_only=True
    )

    class Meta:
        model = MaterialMapping
        fields = [
            'id',
            'material',
            'organization_code',
            'original_material_code',
            'original_description',
            'standard_material',
            'common_material_code',
            'standardized_description',
            'confidence_score',
            'matching_method',
            'approval_status',
            'is_active',
            'approved_by',
            'approved_at',
            'created_at',
        ]


class HarmonizationCreateSerializer(serializers.Serializer):
    material_ids = serializers.ListField(
        child=serializers.IntegerField(), min_length=1
    )
    standard_material_id = serializers.IntegerField()
    confidence_score = serializers.FloatField(default=1.0, min_value=0.0, max_value=1.0)
    matching_method = serializers.ChoiceField(
        choices=MaterialMapping.MatchingMethod.choices,
        default=MaterialMapping.MatchingMethod.MANUAL,
    )
    approve_immediately = serializers.BooleanField(default=False)
    replace_existing = serializers.BooleanField(default=True)

