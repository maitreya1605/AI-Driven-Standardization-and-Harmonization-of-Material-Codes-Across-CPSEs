from django.contrib import admin
from .models import NamingTemplate, StandardMaterial


@admin.register(NamingTemplate)
class NamingTemplateAdmin(admin.ModelAdmin):
    list_display = ('category', 'template_pattern', 'is_active', 'updated_at')


@admin.register(StandardMaterial)
class StandardMaterialAdmin(admin.ModelAdmin):
    list_display = ('common_material_code', 'standardized_description', 'category', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('common_material_code', 'standardized_description')
