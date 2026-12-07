import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction


class BaseModel(models.Model):
    """UUID + horodatage: indispensables pour la synchronisation local <-> cloud."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        abstract = True


class School(BaseModel):
    """Identité de l'établissement (une seule fiche)."""

    name = models.CharField("Nom de l'établissement", max_length=200, default="Mon établissement")
    motto = models.CharField("Devise", max_length=200, blank=True)
    code = models.CharField("Code / numéro d'agrément", max_length=50, blank=True)
    logo = models.ImageField(upload_to="school/", blank=True, null=True)
    address = models.CharField(max_length=255, blank=True)
    commune = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    primary_color = models.CharField(max_length=9, default="#2563eb")
    passing_grade = models.DecimalField("Note de passage (%)", max_digits=5, decimal_places=2, default=50)

    class Meta:
        verbose_name = "Établissement"
        verbose_name_plural = "Établissement"

    def __str__(self):
        return self.name

    @classmethod
    def get(cls):
        obj = cls.objects.first()
        return obj or cls.objects.create()

    def save(self, *args, **kwargs):
        if not self.pk or not School.objects.exclude(pk=self.pk).exists():
            return super().save(*args, **kwargs)
        raise ValidationError("Un seul établissement est autorisé dans cette installation.")


class AcademicYear(BaseModel):
    class Status(models.TextChoices):
        FORECAST = "forecast", "Prévisionnelle"
        ACTIVE = "active", "Active"
        CLOSED = "closed", "Clôturée"
        ARCHIVED = "archived", "Archivée"

    name = models.CharField(max_length=20, unique=True, help_text="Ex: 2026-2027")
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.FORECAST)

    class Meta:
        ordering = ["-start_date"]
        verbose_name = "Année académique"
        verbose_name_plural = "Années académiques"

    def __str__(self):
        return self.name

    @property
    def is_open(self):
        return self.status in (self.Status.ACTIVE, self.Status.FORECAST)

    def ensure_open(self):
        if not self.is_open:
            raise ValidationError(f"L'année {self.name} est clôturée : modification impossible.")

    @classmethod
    def current(cls):
        return cls.objects.filter(status=cls.Status.ACTIVE).first()

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.status == self.Status.ACTIVE:
                # une seule année active ; l'ancienne est clôturée, jamais écrasée
                AcademicYear.objects.filter(status=self.Status.ACTIVE).exclude(pk=self.pk).update(
                    status=self.Status.CLOSED
                )
            super().save(*args, **kwargs)


class Period(BaseModel):
    """Périodes configurables par école (période 1, 2, 3, examens, rattrapage...)."""

    year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="periods")
    name = models.CharField(max_length=60)
    order = models.PositiveSmallIntegerField(default=1)
    start_date = models.DateField()
    end_date = models.DateField()
    is_exam = models.BooleanField("Période d'examens", default=False)

    class Meta:
        ordering = ["year", "order"]
        unique_together = [("year", "order")]

    def __str__(self):
        return f"{self.name} ({self.year})"


class ImmutableQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Le journal d'audit est immuable.")

    def delete(self):
        raise ValidationError("Le journal d'audit est immuable.")


class AuditLog(models.Model):
    """Journal d'audit en ajout seul : ni modification ni suppression."""

    id = models.BigAutoField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    username = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=20, blank=True)
    action = models.CharField(max_length=30)
    model = models.CharField(max_length=100)
    object_id = models.CharField(max_length=64, blank=True)
    object_repr = models.CharField(max_length=255, blank=True)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    reason = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Entrée d'audit"
        verbose_name_plural = "Journal d'audit"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Le journal d'audit est immuable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Le journal d'audit est immuable.")

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.username} {self.action} {self.model}"
