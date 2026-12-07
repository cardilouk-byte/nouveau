from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import render
from rest_framework import status as http
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import ACCOUNTANT, ADMIN, INSPECTOR, PARENT, SECRETARY, STUDENT, TEACHER
from apps.academics.models import Classroom
from apps.core.api import BaseViewSet
from apps.core.models import School

from .models import Enrollment, Guardian, IssuedDocument, Student, StudentDocument, Transfer
from .scope import scoped_students
from .serializers import (
    EnrollmentSerializer, GuardianSerializer, StudentDocumentSerializer,
    StudentLiteSerializer, StudentSerializer, TransferSerializer,
)

ALL_READ = {ADMIN, SECRETARY, TEACHER, ACCOUNTANT, INSPECTOR, PARENT, STUDENT}


class StudentViewSet(BaseViewSet):
    queryset = Student.objects.prefetch_related("guardians")
    read_roles = ALL_READ
    write_roles = {ADMIN, SECRETARY}
    action_roles = {
        "bulletin": {ADMIN, SECRETARY, TEACHER, INSPECTOR, PARENT, STUDENT},
        "bulletin_pdf": {ADMIN, SECRETARY, INSPECTOR, PARENT, STUDENT},
        "certificate": {ADMIN, SECRETARY},
        "transfer": {ADMIN, SECRETARY},
        "dossier": {ADMIN, SECRETARY, INSPECTOR},
    }
    filterset_fields = ["status", "sex", "commune", "enrollments__classroom", "enrollments__year"]
    search_fields = ["first_name", "last_name", "matricule"]
    ordering_fields = ["last_name", "first_name", "matricule"]

    def get_queryset(self):
        return super().get_queryset().filter(pk__in=scoped_students(self.request.user).values("pk"))

    def get_serializer_class(self):
        if self.request.user.role in (TEACHER, PARENT, STUDENT) and self.action in ("list", "retrieve"):
            return StudentLiteSerializer if self.request.user.role == TEACHER else StudentSerializer
        return StudentSerializer

    @action(detail=True, methods=["get"])
    def bulletin(self, request, pk=None):
        from apps.grading.services import compute_bulletin

        student = self.get_object()
        data = compute_bulletin(student, period_id=request.query_params.get("period"),
                                year_id=request.query_params.get("year"))
        if data is None:
            raise ValidationError("Aucune inscription trouvée pour cet élève.")
        return Response(data)

    @action(detail=True, methods=["get"], url_path="bulletin-pdf")
    def bulletin_pdf(self, request, pk=None):
        from apps.grading.services import compute_bulletin
        from apps.core.pdf import bulletin_pdf

        student = self.get_object()
        data = compute_bulletin(student, period_id=request.query_params.get("period"),
                                year_id=request.query_params.get("year"))
        if data is None:
            raise ValidationError("Aucune inscription trouvée pour cet élève.")
        doc = IssuedDocument.objects.create(
            kind="bulletin", student=student, issued_by=request.user,
            label=f"Bulletin {data['period'] or data['year']}", payload={k: data[k] for k in ("year", "period", "classroom", "general_average", "rank")},
        )
        pdf = bulletin_pdf(data, student, doc)
        resp = HttpResponse(pdf, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="bulletin-{student.matricule}.pdf"'
        return resp

    @action(detail=True, methods=["get"])
    def certificate(self, request, pk=None):
        from apps.core.pdf import certificate_pdf

        student = self.get_object()
        enrollment = student.current_enrollment()
        if not enrollment:
            raise ValidationError("L'élève n'a pas d'inscription active.")
        doc = IssuedDocument.objects.create(
            kind="certificate", student=student, issued_by=request.user,
            label=f"Certificat de scolarité {enrollment.year.name}",
            payload={"classroom": enrollment.classroom.name, "year": enrollment.year.name},
        )
        resp = HttpResponse(certificate_pdf(student, enrollment, doc), content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="certificat-{student.matricule}.pdf"'
        return resp

    @action(detail=True, methods=["get"])
    def dossier(self, request, pk=None):
        """Dossier complet : fiche, historique scolaire, présences, paiements, documents."""
        from apps.attendance.models import Attendance, DisciplineRecord
        from apps.finance.models import Payment

        student = self.get_object()
        return Response({
            "student": StudentSerializer(student, context={"request": request}).data,
            "enrollments": EnrollmentSerializer(student.enrollments.all(), many=True).data,
            "transfers": TransferSerializer(student.transfers.all(), many=True).data,
            "attendance": {
                "absent": Attendance.objects.filter(student=student, status="absent").count(),
                "late": Attendance.objects.filter(student=student, status="late").count(),
            },
            "discipline": DisciplineRecord.objects.filter(student=student).count(),
            "payments_total": str(sum(p.amount for p in Payment.objects.filter(student_fee__student=student))),
            "documents": StudentDocumentSerializer(student.documents.all(), many=True, context={"request": request}).data,
        })

    @action(detail=True, methods=["post"])
    def transfer(self, request, pk=None):
        """Transfert interne (changement de classe) ou externe (départ), avec historique."""
        student = self.get_object()
        kind = request.data.get("kind", "internal")
        reason = request.data.get("reason", "")
        current = student.current_enrollment()
        with transaction.atomic():
            if kind == "internal":
                to = Classroom.objects.filter(pk=request.data.get("to_classroom")).first()
                if not to or not current:
                    raise ValidationError("Classe de destination ou inscription actuelle introuvable.")
                if to.year_id != current.year_id:
                    raise ValidationError("La classe de destination doit être de la même année.")
                old_classroom = current.classroom
                current.classroom = to
                current.save()
                t = Transfer.objects.create(student=student, kind="internal", from_classroom=old_classroom,
                                            to_classroom=to, reason=reason, approved_by=request.user)
            else:
                if current:
                    current.status = "transferred"
                    current.save()
                student.status = "transferred"
                student.save()
                t = Transfer.objects.create(student=student, kind="out", from_classroom=current.classroom if current else None,
                                            other_school=request.data.get("other_school", ""), reason=reason,
                                            approved_by=request.user)
        return Response(TransferSerializer(t).data, status=http.HTTP_201_CREATED)


class GuardianViewSet(BaseViewSet):
    queryset = Guardian.objects.select_related("student")
    serializer_class = GuardianSerializer
    read_roles = {ADMIN, SECRETARY, INSPECTOR, PARENT}
    write_roles = {ADMIN, SECRETARY}
    filterset_fields = ["student"]

    def get_queryset(self):
        return super().get_queryset().filter(student__in=scoped_students(self.request.user))


class EnrollmentViewSet(BaseViewSet):
    queryset = Enrollment.objects.select_related("student", "classroom", "year")
    serializer_class = EnrollmentSerializer
    read_roles = {ADMIN, SECRETARY, TEACHER, INSPECTOR, PARENT, STUDENT}
    write_roles = {ADMIN, SECRETARY}
    filterset_fields = ["student", "classroom", "year", "status"]

    def get_queryset(self):
        return super().get_queryset().filter(student__in=scoped_students(self.request.user))


class TransferViewSet(BaseViewSet):
    queryset = Transfer.objects.select_related("student")
    serializer_class = TransferSerializer
    http_method_names = ["get", "head", "options"]
    read_roles = {ADMIN, SECRETARY, INSPECTOR}
    filterset_fields = ["student", "kind"]


class StudentDocumentViewSet(BaseViewSet):
    queryset = StudentDocument.objects.select_related("student")
    serializer_class = StudentDocumentSerializer
    read_roles = {ADMIN, SECRETARY, INSPECTOR}
    write_roles = {ADMIN, SECRETARY}
    filterset_fields = ["student", "kind"]

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)


def verify_document(request, token):
    """Page publique de vérification d'authenticité (QR code)."""
    try:
        doc = IssuedDocument.objects.select_related("student").get(token=token)
    except IssuedDocument.DoesNotExist:
        return render(request, "verify/result.html", {"valid": False, "school": School.get()}, status=404)
    return render(request, "verify/result.html", {"valid": True, "doc": doc, "school": School.get()})
