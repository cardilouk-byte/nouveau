import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.academics.models import Classroom
from apps.core.models import AcademicYear, BaseModel


class Student(BaseModel):
    class Sex(models.TextChoices):
        M = "M", "Masculin"
        F = "F", "Féminin"

    class Status(models.TextChoices):
        ACTIVE = "active", "Actif"
        TRANSFERRED = "transferred", "Transféré"
        GRADUATED = "graduated", "Diplômé"
        LEFT = "left", "Sorti"

    matricule = models.CharField(max_length=20, unique=True, blank=True)
    first_name = models.CharField("Prénom", max_length=100)
    last_name = models.CharField("Nom", max_length=100)
    sex = models.CharField(max_length=1, choices=Sex.choices)
    birth_date = models.DateField(null=True, blank=True)
    birth_place = models.CharField(max_length=150, blank=True)
    address = models.CharField(max_length=255, blank=True)
    commune = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    photo = models.ImageField(upload_to="students/photos/", null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    notes = models.TextField(blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="student_profile",
    )

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.matricule})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if not self.matricule:
            prefix = str(timezone.now().year)
            last = Student.objects.filter(matricule__startswith=prefix).order_by("-matricule").first()
            n = int(last.matricule[len(prefix):]) + 1 if last else 1
            self.matricule = f"{prefix}{n:05d}"
        super().save(*args, **kwargs)

    def current_enrollment(self):
        return (
            self.enrollments.filter(status="active")
            .select_related("classroom", "classroom__level", "year")
            .order_by("-year__start_date")
            .first()
        )


class Guardian(BaseModel):
    class Relation(models.TextChoices):
        FATHER = "father", "Père"
        MOTHER = "mother", "Mère"
        TUTOR = "tutor", "Tuteur / Tutrice"
        OTHER = "other", "Autre"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="guardians")
    full_name = models.CharField(max_length=150)
    relation = models.CharField(max_length=10, choices=Relation.choices, default=Relation.TUTOR)
    phone = models.CharField(max_length=50, blank=True)
    whatsapp = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    profession = models.CharField(max_length=100, blank=True)
    is_primary = models.BooleanField(default=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="guardianships", limit_choices_to={"role": "parent"},
    )

    def __str__(self):
        return f"{self.full_name} ({self.get_relation_display()})"


class Enrollment(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Inscrit"
        PROMOTED = "promoted", "Promu"
        REPEATED = "repeated", "Redoublant"
        TRANSFERRED = "transferred", "Transféré"
        LEFT = "left", "Sorti"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments")
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT, related_name="enrollments")
    year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="enrollments", editable=False)
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        unique_together = [("student", "year")]
        ordering = ["-year__start_date"]

    def save(self, *args, **kwargs):
        self.year = self.classroom.year
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} – {self.classroom}"


class Transfer(BaseModel):
    class Kind(models.TextChoices):
        INTERNAL = "internal", "Entre classes"
        OUT = "out", "Vers un autre établissement"
        IN = "in", "Depuis un autre établissement"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="transfers")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    from_classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    to_classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    other_school = models.CharField(max_length=200, blank=True)
    date = models.DateField(default=timezone.localdate)
    reason = models.CharField(max_length=255, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


class StudentDocument(BaseModel):
    """Archives numériques : pièces administratives du dossier."""

    class Kind(models.TextChoices):
        BIRTH = "birth", "Acte de naissance"
        REPORT = "report", "Ancien bulletin"
        CERTIFICATE = "certificate", "Certificat"
        DIPLOMA = "diploma", "Diplôme"
        MEDICAL = "medical", "Document médical"
        OTHER = "other", "Autre"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.OTHER)
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to="students/documents/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.title


class IssuedDocument(BaseModel):
    """Document officiel émis (bulletin, certificat, reçu) vérifiable via QR code."""

    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    kind = models.CharField(max_length=20)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="issued_documents")
    label = models.CharField(max_length=200)
    payload = models.JSONField(default=dict)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.kind} – {self.label}"
