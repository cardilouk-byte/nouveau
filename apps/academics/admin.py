from django.contrib import admin

from .models import Classroom, ClassSubject, Level, Subject


class ClassSubjectInline(admin.TabularInline):
    model = ClassSubject
    extra = 0


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ("name", "cycle", "order")
    list_filter = ("cycle",)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name",)


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "level", "year", "capacity", "homeroom_teacher")
    list_filter = ("year", "level__cycle")
    search_fields = ("name",)
    inlines = [ClassSubjectInline]
