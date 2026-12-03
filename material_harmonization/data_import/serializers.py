import json
import os
from django.conf import settings
from rest_framework import serializers
from .models import ImportJob


class ImportJobSerializer(serializers.ModelSerializer):
    organization_code = serializers.CharField(
        source='organization.organization_code', read_only=True
    )

    class Meta:
        model = ImportJob
        fields = [
            'id',
            'organization',
            'organization_code',
            'uploaded_file',
            'file_type',
            'status',
            'column_mapping',
            'total_rows',
            'successful_rows',
            'failed_rows',
            'created_by',
            'created_at',
            'completed_at',
        ]
        read_only_fields = [
            'id',
            'file_type',
            'status',
            'total_rows',
            'successful_rows',
            'failed_rows',
            'created_by',
            'created_at',
            'completed_at',
        ]


class FileUploadSerializer(serializers.Serializer):
    organization = serializers.IntegerField(required=False)
    file = serializers.FileField()
    column_mapping = serializers.JSONField(required=False, default=dict)

    def validate_file(self, value):
        ext = os.path.splitext(value.name)[1].lower()
        allowed = getattr(settings, 'ALLOWED_UPLOAD_EXTENSIONS', ['.csv', '.xlsx', '.xls'])
        if ext not in allowed:
            raise serializers.ValidationError(
                f"Invalid file extension '{ext}'. Allowed: {', '.join(allowed)}"
            )
        max_mb = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 10)
        if value.size > max_mb * 1024 * 1024:
            raise serializers.ValidationError(f'File size exceeds {max_mb} MB limit.')
        return value

    def validate_column_mapping(self, value):
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                raise serializers.ValidationError('column_mapping must be valid JSON.')
        return value or {}

