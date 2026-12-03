from django.contrib import admin
from .models import MaterialMapping


@admin.register(MaterialMapping)
class MaterialMappingAdmin(admin.ModelAdmin):
    list_display = ('material', 'standard_material', 'confidence_score', 'approval_status', 'is_active')
    list_filter = ('approval_status', 'is_active', 'matching_method')
