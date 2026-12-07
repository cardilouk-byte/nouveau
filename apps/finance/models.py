from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from apps.academics.models import Level
from apps.core.models import AcademicYear, BaseModel
from apps.students.models import Student


class FeeType(BaseModel):
    class Category(models.TextChoices):
        REGISTRATION = "registration", "Frais d'inscription"
        TUITION = "tuition", "Frais de scolarité"
        EXAM = "exam", "Frais d'examens"
        TRANSPORT = "transport", "Frais de transport"
        DOCUMENT = "document", "Frais de documents"
        UNIFORM = "uniform", "Uniformes"
        OTHER = "other", "Autres services"

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=14, choices=Category.choices)
    default_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    level = models.ForeignKey(Level, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                              help_text="Laisser vide pour tous les niveaux")
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class StudentFee(BaseModel):
    """Montant dû par un élève (échéance)."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fees")
    year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="fees")
    fee_type = models.ForeignKey(FeeType, on_delete=models.PROTECT, related_name="fees")
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["due_date", "created_at"]

    @property
    def paid(self):
        return self.payments.aggregate(t=Sum("amount"))["t"] or Decimal(0)

    @property
    def balance(self):
        return self.amount_due - self.discount - self.paid

    def __str__(self):
        return f"{self.student} – {self.fee_type} ({self.year})"


class Payment(BaseModel):
    """Paiement : en ajout seul (pas de suppression via l'API)."""

    class Method(models.TextChoices):
        CASH = "cash", "Espèces"
        MONCASH = "moncash", "MonCash"
        NATCASH = "natcash", "NatCash"
        BANK = "bank", "Banque / virement"
        CHECK = "check", "Chèque"

    student_fee = models.ForeignKey(StudentFee, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=8, choices=Method.choices, default=Method.CASH)
    paid_at = models.DateField(default=timezone.localdate)
    reference = models.CharField("Référence (n° transaction)", max_length=100, blank=True)
    receipt_number = models.CharField(max_length=30, unique=True, blank=True, editable=False)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-paid_at", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            prefix = f"REC-{timezone.now().year}-"
            last = Payment.objects.filter(receipt_number__startswith=prefix).order_by("-receipt_number").first()
            n = int(last.receipt_number.split("-")[-1]) + 1 if last else 1
            self.receipt_number = f"{prefix}{n:06d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.receipt_number} – {self.amount}"


class OtherIncome(BaseModel):
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.description


class Expense(BaseModel):
    class Category(models.TextChoices):
        TEACHER_SALARY = "teacher_salary", "Salaires des enseignants"
        STAFF_SALARY = "staff_salary", "Salaires du personnel"
        ELECTRICITY = "electricity", "Électricité"
        WATER_INTERNET = "water_internet", "Eau et internet"
        SUPPLIES = "supplies", "Fournitures scolaires"
        IT = "it", "Matériel informatique"
        MAINTENANCE = "maintenance", "Entretien des bâtiments"
        SPORTS = "sports", "Dépenses sportives"
        TRIPS = "trips", "Excursions et sorties"
        CULTURE = "culture", "Activités culturelles"
        CEREMONY = "ceremony", "Cérémonies"
        EMERGENCY = "emergency", "Urgences et imprévus"
        OTHER = "other", "Autres"

    category = models.CharField(max_length=16, choices=Category.choices)
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate)
    paid_to = models.CharField(max_length=150, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    year = models.ForeignKey(AcademicYear, null=True, blank=True, on_delete=models.SET_NULL, related_name="expenses")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.get_category_display()} – {self.amount}"


class Budget(BaseModel):
    class Flow(models.TextChoices):
        INCOME = "income", "Recette"
        EXPENSE = "expense", "Dépense"

    year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="budgets")
    flow = models.CharField(max_length=7, choices=Flow.choices)
    category = models.CharField(max_length=20, help_text="Catégorie de frais ou de dépense")
    planned_amount = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        unique_together = [("year", "flow", "category")]
