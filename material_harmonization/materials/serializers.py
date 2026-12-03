from rest_framework import serializers
from .models import Material


class MaterialSerializer(serializers.ModelSerializer):
    organization_code = serializers.CharField(
        source='organization.organization_code', read_only=True
    )
    organization_name = serializers.CharField(
        source='organization.name', read_only=True
    )

    class Meta:
        model = Material
        fields = [
            'id',
            'organization',
            'organization_code',
            'organization_name',
            'original_material_code',
            'original_description',
            'normalized_description',
            'category',
            'subcategory',
            'manufacturer',
            'technical_specifications',
            'unit_of_measurement',
            'source_file',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'normalized_description', 'created_at', 'updated_at']

    def validate(self, attrs):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        org = attrs.get('organization') or getattr(self.instance, 'organization', None)

        if user and not user.is_superadmin:
            if org and org.id != user.organization_id:
                raise serializers.ValidationError(
                    {'organization': 'You cannot create or modify materials for another organization.'}
                )
        return attrs

