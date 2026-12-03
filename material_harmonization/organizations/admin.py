from django.contrib import admin
from .models import Organization


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('organization_code', 'name', 'organization_type', 'is_active', 'created_at')
    search_fields = ('organization_code', 'name')
    list_filter = ('organization_type', 'is_active')
