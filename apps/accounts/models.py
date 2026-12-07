from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Role(models.TextChoices):
    ADMIN = "admin", "Administrateur / Directeur"
    TEACHER = "teacher", "Professeur"
    SECRETARY = "secretary", "Secrétaire"
    ACCOUNTANT = "accountant", "Comptable"
    PARENT = "parent", "Parent / Tuteur"
    STUDENT = "student", "Élève"
    INSPECTOR = "inspector", "Inspecteur / Analyste"


class User(AbstractUser):
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.TEACHER)
    phone = models.CharField(max_length=30, blank=True)
    # Portail d'inspection : accès temporaire
    access_expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["last_name", "first_name", "username"]

    @property
    def is_access_expired(self):
        return bool(self.access_expires_at and timezone.now() > self.access_expires_at)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = Role.ADMIN
        if self.role == Role.ADMIN:
            self.is_staff = True
            self.is_superuser = True
        elif self.role in (Role.SECRETARY, Role.ACCOUNTANT):
            self.is_staff = True
        else:
            self.is_staff = False
        super().save(*args, **kwargs)

    def __str__(self):
        return self.get_full_name() or self.username
