from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'organization', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'organization')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('CPSE Role & Organization', {'fields': ('organization', 'role', 'phone')}),
    )
