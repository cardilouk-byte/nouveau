from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.academics.models import ClassSubject
from apps.core.models import BaseModel, Period
from apps.students.models import Student


class Evaluation(BaseModel):
    class Kind(models.TextChoices):
        HOMEWORK = "homework", "Devoir"
        QUIZ = "quiz", "Quiz"
        EXAM = "exam", "Examen"
        COMPOSITION = "composition", "Composition"
        MAKEUP = "makeup", "Rattrapage"

    class_subject = models.ForeignKey(ClassSubject, on_delete=models.CASCADE, related_name="evaluations")
    period = models.ForeignKey(Period, on_delete=models.PROTECT, related_name="evaluations")
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.HOMEWORK)
    max_score = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    date = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True)
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-date", "title"]

    def __str__(self):
        return f"{self.title} – {self.class_subject}"


class Grade(BaseModel):
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name="grades")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="grades")
    score = models.DecimalField(max_digits=6, decimal_places=2)
    percent = models.DecimalField(max_digits=5, decimal_places=2, editable=False, default=0)
    remark = models.CharField(max_length=255, blank=True)
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("evaluation", "student")]

    def save(self, *args, **kwargs):
        mx = self.evaluation.max_score or Decimal(100)
        self.percent = (Decimal(self.score) * 100 / mx).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} {self.score}/{self.evaluation.max_score}"


class Quiz(BaseModel):
    evaluation = models.OneToOneField(Evaluation, on_delete=models.CASCADE, related_name="quiz")
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    open_from = models.DateTimeField(null=True, blank=True)
    open_until = models.DateTimeField(null=True, blank=True)
    max_attempts = models.PositiveSmallIntegerField(default=1)

    def __str__(self):
        return f"Quiz: {self.evaluation.title}"

    @property
    def total_points(self):
        return sum((q.points for q in self.questions.all()), Decimal(0))


class Question(BaseModel):
    class Kind(models.TextChoices):
        MCQ = "mcq", "Choix multiple (QCM)"
        TRUE_FALSE = "tf", "Vrai ou faux"
        OPEN = "open", "Question ouverte"
        NUMERIC = "numeric", "Exercice numérique"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.MCQ)
    text = models.TextField()
    points = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    order = models.PositiveSmallIntegerField(default=0)
    numeric_answer = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)
    tolerance = models.DecimalField(max_digits=10, decimal_places=4, default=0)

    class Meta:
        ordering = ["order", "created_at"]


class Choice(BaseModel):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(max_length=300)
    is_correct = models.BooleanField(default=False)


class Attempt(BaseModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "En cours"
        SUBMITTED = "submitted", "Remis (correction manuelle en attente)"
        GRADED = "graded", "Corrigé"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attempts")
    started_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.IN_PROGRESS)

    class Meta:
        ordering = ["-started_at"]


class Answer(BaseModel):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    choice = models.ForeignKey(Choice, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    text = models.TextField(blank=True)
    numeric_value = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)
    points_awarded = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = [("attempt", "question")]
