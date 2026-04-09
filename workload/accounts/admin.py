from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'manager', 'is_active')
    list_filter = ('role', 'is_active', 'manager')
    search_fields = ('username', 'first_name', 'last_name', 'email')

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Роль и иерархия', {
            'fields': ('role', 'manager', 'position', 'daily_capacity', 'monthly_capacity')
        }),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Роль и иерархия', {
            'fields': ('role', 'manager', 'position')
        }),
    )