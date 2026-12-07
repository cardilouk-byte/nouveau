from django.contrib import admin

from .models import Enrollment, Guardian, IssuedDocument, Student, StudentDocument, Transfer


class GuardianInline(admin.TabularInline):
    model = Guardian
    extra = 0


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0


class DocumentInline(admin.TabularInline):
    model = StudentDocument
    extra = 0


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("matricule", "last_name", "first_name", "sex", "status")
    list_filter = ("status", "sex", "commune")
    search_fields = ("matricule", "first_name", "last_name")
    inlines = [GuardianInline, EnrollmentInline, DocumentInline]


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "classroom", "year", "status")
    list_filter = ("year", "status", "classroom")


admin.site.register(Transfer)


@admin.register(IssuedDocument)
class IssuedDocumentAdmin(admin.ModelAdmin):
    list_display = ("kind", "label", "student", "created_at", "token")
    list_filter = ("kind",)
    readonly_fields = ("token", "kind", "student", "label", "payload", "issued_by")
