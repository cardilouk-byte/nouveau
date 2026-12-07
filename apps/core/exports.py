import io

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.views import APIView

from apps.accounts.permissions import ACCOUNTANT, ADMIN, INSPECTOR, SECRETARY, RolePermission

from .audit import set_context
from .middleware import client_ip

# type -> (rôles autorisés, builder)
def _students():
    from apps.students.models import Enrollment

    head = ["Matricule", "Nom", "Prénom", "Sexe", "Naissance", "Commune", "Classe", "Année", "Statut"]
    rows = []
    for e in Enrollment.objects.filter(status="active").select_related("student", "classroom", "year"):
        s = e.student
        rows.append([s.matricule, s.last_name, s.first_name, s.sex, s.birth_date, s.commune, e.classroom.name, e.year.name, s.status])
    return head, rows


def _grades():
    from apps.grading.models import Grade

    head = ["Matricule", "Élève", "Classe", "Matière", "Période", "Évaluation", "Note", "Max", "%"]
    rows = []
    qs = Grade.objects.select_related("student", "evaluation__class_subject__subject", "evaluation__class_subject__classroom", "evaluation__period")
    for g in qs.filter(evaluation__published=True):
        ev = g.evaluation
        rows.append([g.student.matricule, g.student.full_name, ev.class_subject.classroom.name, ev.class_subject.subject.name,
                     ev.period.name, ev.title, float(g.score), float(ev.max_score), float(g.percent)])
    return head, rows


def _payments():
    from apps.finance.models import Payment

    head = ["Reçu", "Date", "Élève", "Frais", "Montant", "Mode", "Référence"]
    rows = [[p.receipt_number, p.paid_at, p.student_fee.student.full_name, p.student_fee.fee_type.name, float(p.amount),
             p.get_method_display(), p.reference]
            for p in Payment.objects.select_related("student_fee__student", "student_fee__fee_type")]
    return head, rows


def _expenses():
    from apps.finance.models import Expense

    head = ["Date", "Catégorie", "Description", "Montant", "Bénéficiaire", "Référence"]
    rows = [[e.date, e.get_category_display(), e.description, float(e.amount), e.paid_to, e.reference] for e in Expense.objects.all()]
    return head, rows


EXPORTS = {
    "students": ({ADMIN, SECRETARY, INSPECTOR}, _students),
    "grades": ({ADMIN, SECRETARY, INSPECTOR}, _grades),
    "payments": ({ADMIN, ACCOUNTANT, INSPECTOR}, _payments),
    "expenses": ({ADMIN, ACCOUNTANT, INSPECTOR}, _expenses),
}


class ExportView(APIView):
    """GET /api/export/<students|grades|payments|expenses>/ -> fichier Excel."""

    permission_classes = [RolePermission]
    read_roles = {ADMIN, SECRETARY, INSPECTOR, ACCOUNTANT}

    def get(self, request, kind):
        if kind not in EXPORTS:
            raise NotFound("Type d'export inconnu.")
        roles, builder = EXPORTS[kind]
        if not (request.user.is_superuser or request.user.role in roles):
            raise PermissionDenied()
        set_context(request.user, client_ip(request))
        head, rows = builder()
        wb = Workbook()
        ws = wb.active
        ws.title = kind
        ws.append(head)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in rows:
            ws.append(r)
        buf = io.BytesIO()
        wb.save(buf)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = f'attachment; filename="{kind}.xlsx"'
        # l'export de données est lui-même tracé
        from .models import AuditLog
        AuditLog.objects.create(user=request.user, username=request.user.username, role=request.user.role,
                                action="export", model=f"export.{kind}", new_value={"rows": len(rows)},
                                ip_address=client_ip(request))
        return resp
