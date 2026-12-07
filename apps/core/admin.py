from django.contrib import admin

from .models import AcademicYear, AuditLog, Period, School


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not School.objects.exists()


class PeriodInline(admin.TabularInline):
    model = Period
    extra = 0


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "status")
    list_filter = ("status",)
    inlines = [PeriodInline]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "username", "role", "action", "model", "object_repr", "ip_address")
    list_filter = ("action", "model", "role")
    search_fields = ("username", "object_repr", "object_id", "reason")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
