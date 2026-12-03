from django.contrib import admin
from .models import Material


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('original_material_code', 'organization', 'category', 'unit_of_measurement', 'created_at')
    search_fields = ('original_material_code', 'original_description', 'normalized_description')
    list_filter = ('organization', 'category')
