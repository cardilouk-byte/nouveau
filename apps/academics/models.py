from django.conf import settings
from django.db import models

from apps.core.models import AcademicYear, BaseModel


class Level(BaseModel):
    class Cycle(models.TextChoices):
        PRESCHOOL = "preschool", "Préscolaire"
        FUNDAMENTAL = "fundamental", "Fondamental"
        SECONDARY = "secondary", "Secondaire"

    name = models.CharField(max_length=60, unique=True, help_text="Ex: 8ème AF, Grande section, Rhéto")
    cycle = models.CharField(max_length=12, choices=Cycle.choices)
    order = models.PositiveSmallIntegerField(default=1, help_text="Ordre de passage au niveau suivant")

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.name

    @property
    def next_level(self):
        return Level.objects.filter(order__gt=self.order).order_by("order").first()


class Classroom(BaseModel):
    name = models.CharField(max_length=60, help_text="Ex: 8ème AF A")
    level = models.ForeignKey(Level, on_delete=models.PROTECT, related_name="classrooms")
    year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="classrooms")
    room = models.CharField("Salle", max_length=60, blank=True)
    capacity = models.PositiveSmallIntegerField(default=40)
    homeroom_teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="homerooms", limit_choices_to={"role": "teacher"},
    )

    class Meta:
        ordering = ["year", "level__order", "name"]
        unique_together = [("name", "year")]

    def __str__(self):
        return f"{self.name} ({self.year})"


class Subject(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ClassSubject(BaseModel):
    """Matière enseignée dans une classe, avec son professeur et son coefficient."""

    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="class_subjects")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="class_subjects")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="teaching", limit_choices_to={"role": "teacher"},
    )
    coefficient = models.DecimalField(max_digits=4, decimal_places=2, default=1)

    class Meta:
        unique_together = [("classroom", "subject")]
        ordering = ["classroom", "subject__name"]

    def __str__(self):
        return f"{self.subject} – {self.classroom}"
