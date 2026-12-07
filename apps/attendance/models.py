from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.academics.models import Classroom
from apps.core.models import BaseModel
from apps.students.models import Student


class Attendance(BaseModel):
    class Status(models.TextChoices):
        PRESENT = "present", "Présent"
        ABSENT = "absent", "Absent"
        LATE = "late", "En retard"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendances")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PRESENT)
    minutes_late = models.PositiveSmallIntegerField(default=0)
    justified = models.BooleanField(default=False)
    note = models.CharField(max_length=255, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("student", "date")]
        ordering = ["-date", "student__last_name"]

    def __str__(self):
        return f"{self.student} {self.date} {self.status}"


class DisciplineRecord(BaseModel):
    class Kind(models.TextChoices):
        OBSERVATION = "observation", "Observation"
        WARNING = "warning", "Avertissement"
        SANCTION = "sanction", "Sanction"
        REWARD = "reward", "Félicitation"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="discipline_records")
    date = models.DateField(default=timezone.localdate)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.OBSERVATION)
    description = models.TextField()
    sanction = models.CharField(max_length=200, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-date"]
