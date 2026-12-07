from collections import defaultdict
from decimal import Decimal

from django.db.models import Sum
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import ACCOUNTANT, ADMIN, INSPECTOR, PARENT, SECRETARY, RolePermission
from apps.core.api import BaseViewSet
from apps.core.models import AcademicYear
from apps.core.audit import set_context
from apps.core.middleware import client_ip
from apps.students.scope import scoped_students

from .models import Budget, Expense, FeeType, OtherIncome, Payment, StudentFee
from .serializers import (
    BudgetSerializer, ExpenseSerializer, FeeTypeSerializer, OtherIncomeSerializer,
    PaymentSerializer, StudentFeeSerializer,
)

FIN = {ADMIN, ACCOUNTANT}


class FeeTypeViewSet(BaseViewSet):
    queryset = FeeType.objects.all()
    serializer_class = FeeTypeSerializer
    read_roles = FIN | {SECRETARY, INSPECTOR}
    write_roles = FIN


class StudentFeeViewSet(BaseViewSet):
    queryset = StudentFee.objects.select_related("student", "fee_type", "year")
    serializer_class = StudentFeeSerializer
    read_roles = FIN | {SECRETARY, INSPECTOR, PARENT}
    write_roles = FIN
    action_roles = {"debts": FIN | {INSPECTOR}}
    filterset_fields = ["student", "year", "fee_type"]

    def get_queryset(self):
        return super().get_queryset().filter(student__in=scoped_students(self.request.user))

    @action(detail=False, methods=["get"])
    def debts(self, request):
        """Dettes des parents : tous les frais non soldés, regroupés par élève."""
        year = request.query_params.get("year")
        qs = self.get_queryset().filter(year_id=year) if year else self.get_queryset()
        by_student = defaultdict(lambda: {"balance": Decimal(0), "items": 0})
        for fee in qs:
            bal = fee.balance
            if bal > 0:
                d = by_student[(str(fee.student_id), fee.student.full_name, fee.student.matricule)]
                d["balance"] += bal
                d["items"] += 1
        rows = [
            {"student": sid, "name": name, "matricule": mat, "balance": str(v["balance"]), "items": v["items"]}
            for (sid, name, mat), v in by_student.items()
        ]
        rows.sort(key=lambda r: -Decimal(r["balance"]))
        return Response({"count": len(rows), "total": str(sum(Decimal(r["balance"]) for r in rows)), "results": rows})


class PaymentViewSet(BaseViewSet):
    """Paiements : création + lecture seulement (journal de caisse non effaçable)."""

    http_method_names = ["get", "post", "head", "options"]
    queryset = Payment.objects.select_related("student_fee__student", "student_fee__fee_type")
    serializer_class = PaymentSerializer
    read_roles = FIN | {SECRETARY, INSPECTOR, PARENT}
    write_roles = FIN
    action_roles = {"receipt": FIN | {SECRETARY, PARENT}}
    filterset_fields = ["student_fee", "student_fee__student", "method", "paid_at"]
    search_fields = ["receipt_number", "reference", "student_fee__student__last_name"]

    def get_queryset(self):
        return super().get_queryset().filter(student_fee__student__in=scoped_students(self.request.user))

    def perform_create(self, serializer):
        serializer.save(received_by=self.request.user)

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        from apps.core.pdf import receipt_pdf

        payment = self.get_object()
        resp = HttpResponse(receipt_pdf(payment), content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{payment.receipt_number}.pdf"'
        return resp


class OtherIncomeViewSet(BaseViewSet):
    queryset = OtherIncome.objects.all()
    serializer_class = OtherIncomeSerializer
    read_roles = FIN | {INSPECTOR}
    write_roles = FIN
    filterset_fields = ["date"]

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


class ExpenseViewSet(BaseViewSet):
    queryset = Expense.objects.select_related("year")
    serializer_class = ExpenseSerializer
    read_roles = FIN | {INSPECTOR}
    write_roles = FIN
    filterset_fields = ["category", "date", "year"]
    search_fields = ["description", "paid_to", "reference"]

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


class BudgetViewSet(BaseViewSet):
    queryset = Budget.objects.select_related("year")
    serializer_class = BudgetSerializer
    read_roles = FIN | {INSPECTOR}
    write_roles = FIN
    filterset_fields = ["year", "flow"]


def finance_summary(date_from=None, date_to=None):
    pay = Payment.objects.all()
    oth = OtherIncome.objects.all()
    exp = Expense.objects.all()
    if date_from:
        pay, oth, exp = pay.filter(paid_at__gte=date_from), oth.filter(date__gte=date_from), exp.filter(date__gte=date_from)
    if date_to:
        pay, oth, exp = pay.filter(paid_at__lte=date_to), oth.filter(date__lte=date_to), exp.filter(date__lte=date_to)
    zero = Decimal(0)
    income_by_cat = {
        r["student_fee__fee_type__category"]: r["t"]
        for r in pay.values("student_fee__fee_type__category").annotate(t=Sum("amount"))
    }
    expense_by_cat = {r["category"]: r["t"] for r in exp.values("category").annotate(t=Sum("amount"))}
    fees_income = pay.aggregate(t=Sum("amount"))["t"] or zero
    other_income = oth.aggregate(t=Sum("amount"))["t"] or zero
    expenses = exp.aggregate(t=Sum("amount"))["t"] or zero
    return {
        "income_fees": float(fees_income),
        "income_other": float(other_income),
        "income_total": float(fees_income + other_income),
        "expenses_total": float(expenses),
        "balance": float(fees_income + other_income - expenses),
        "income_by_category": {k: float(v) for k, v in income_by_cat.items()},
        "expenses_by_category": {k: float(v) for k, v in expense_by_cat.items()},
    }


class FinanceSummaryView(APIView):
    """Bilan recettes / dépenses. Paramètres: date_from, date_to (YYYY-MM-DD)."""

    permission_classes = [RolePermission]
    read_roles = FIN | {INSPECTOR}

    def get(self, request):
        set_context(request.user, client_ip(request))
        df = parse_date(request.query_params.get("date_from", "") or "")
        dt = parse_date(request.query_params.get("date_to", "") or "")
        return Response(finance_summary(df, dt))


class CashJournalView(APIView):
    """Journal de caisse chronologique (recettes et dépenses)."""

    permission_classes = [RolePermission]
    read_roles = FIN | {INSPECTOR}

    def get(self, request):
        df = parse_date(request.query_params.get("date_from", "") or "")
        dt = parse_date(request.query_params.get("date_to", "") or "")
        entries = []
        pay = Payment.objects.select_related("student_fee__student", "student_fee__fee_type")
        exp = Expense.objects.all()
        oth = OtherIncome.objects.all()
        if df:
            pay, exp, oth = pay.filter(paid_at__gte=df), exp.filter(date__gte=df), oth.filter(date__gte=df)
        if dt:
            pay, exp, oth = pay.filter(paid_at__lte=dt), exp.filter(date__lte=dt), oth.filter(date__lte=dt)
        for p in pay:
            entries.append({"date": p.paid_at.isoformat(), "type": "recette", "label": f"{p.student_fee.fee_type.name} – {p.student_fee.student.full_name}",
                            "ref": p.receipt_number, "in": str(p.amount), "out": "0"})
        for o in oth:
            entries.append({"date": o.date.isoformat(), "type": "recette", "label": o.description, "ref": "", "in": str(o.amount), "out": "0"})
        for e in exp:
            entries.append({"date": e.date.isoformat(), "type": "dépense", "label": e.description, "ref": e.reference, "in": "0", "out": str(e.amount)})
        entries.sort(key=lambda r: r["date"])
        running = Decimal(0)
        for r in entries:
            running += Decimal(r["in"]) - Decimal(r["out"])
            r["balance"] = str(running)
        return Response({"count": len(entries), "results": entries, "closing_balance": str(running)})
