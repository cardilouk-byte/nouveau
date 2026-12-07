from django.contrib import admin

from .models import Choice, Evaluation, Grade, Question, Quiz


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ("title", "class_subject", "period", "kind", "max_score", "published")
    list_filter = ("kind", "published", "period")
    search_fields = ("title",)


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("student", "evaluation", "score", "percent")
    search_fields = ("student__last_name", "student__matricule")


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "kind", "points")
    inlines = [ChoiceInline]


admin.site.register(Quiz)
