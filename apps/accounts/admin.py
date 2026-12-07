from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class SchoolUserAdmin(UserAdmin):
    list_display = ("username", "get_full_name", "role", "is_active", "access_expires_at")
    list_filter = ("role", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("SmartSchool", {"fields": ("role", "phone", "access_expires_at")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("SmartSchool", {"fields": ("role", "phone", "first_name", "last_name", "email")}),
    )
