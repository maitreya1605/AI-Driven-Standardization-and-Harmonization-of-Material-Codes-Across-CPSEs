from rest_framework import serializers
from .models import Organization


class OrganizationSerializer(serializers.ModelSerializer):
    material_count = serializers.IntegerField(source='materials.count', read_only=True)

    class Meta:
        model = Organization
        fields = [
            'id',
            'name',
            'organization_code',
            'organization_type',
            'description',
            'is_active',
            'material_count',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

