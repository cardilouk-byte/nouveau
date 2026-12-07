from django.contrib import admin

from .models import Attendance, DisciplineRecord


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student", "classroom", "date", "status", "minutes_late", "justified")
    list_filter = ("status", "date", "classroom")
    search_fields = ("student__last_name", "student__matricule")


@admin.register(DisciplineRecord)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ("student", "date", "kind", "sanction")
    list_filter = ("kind",)
