from django.contrib import admin
from .models import ImportJob


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'organization', 'file_type', 'status', 'total_rows', 'successful_rows', 'failed_rows', 'created_at')
    list_filter = ('status', 'file_type', 'organization')
