from django.contrib.auth import logout
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.accounts.permissions import (
    ACCOUNTANT, ADMIN, INSPECTOR, PARENT, SECRETARY, STUDENT, TEACHER, RolePermission,
)

from .api import BaseViewSet, ReadOnlyMixin
from .audit import set_context
from .middleware import client_ip
from .models import AcademicYear, AuditLog, Period, School
from .serializers import AcademicYearSerializer, AuditLogSerializer, PeriodSerializer, SchoolSerializer
from .stats import compare_years, dashboard_stats

EVERYONE = {r.value for r in Role}


class SchoolView(APIView):
    permission_classes = [RolePermission]
    read_roles = EVERYONE
    write_roles = {ADMIN}

    def get(self, request):
        return Response(SchoolSerializer(School.get(), context={"request": request}).data)

    def put(self, request):
        set_context(request.user, client_ip(request), request.headers.get("X-Audit-Reason", ""))
        ser = SchoolSerializer(School.get(), data=request.data, partial=True, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class AcademicYearViewSet(BaseViewSet):
    queryset = AcademicYear.objects.prefetch_related("periods")
    serializer_class = AcademicYearSerializer
    read_roles = EVERYONE
    write_roles = {ADMIN}
    action_roles = {"compare": {ADMIN, INSPECTOR}}
    filterset_fields = ["status"]

    def _set_status(self, request, year, status):
        year.status = status
        year.save()
        return Response(AcademicYearSerializer(year).data)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        return self._set_status(request, self.get_object(), AcademicYear.Status.ACTIVE)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        return self._set_status(request, self.get_object(), AcademicYear.Status.CLOSED)

    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        return self._set_status(request, self.get_object(), AcademicYear.Status.ARCHIVED)

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        """Réouverture avec autorisation : un motif est obligatoire (tracé dans l'audit)."""
        year = self.get_object()
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise ValidationError("Un motif est obligatoire pour rouvrir une année.")
        if AcademicYear.objects.filter(status="active").exclude(pk=year.pk).exists():
            raise ValidationError("Clôturez d'abord l'année active avant d'en rouvrir une autre.")
        set_context(request.user, client_ip(request), reason)
        return self._set_status(request, year, AcademicYear.Status.ACTIVE)

    @action(detail=False, methods=["get"])
    def compare(self, request):
        ids = [i for i in request.query_params.get("years", "").split(",") if i]
        return Response(compare_years(ids))

    @action(detail=True, methods=["post"])
    def promote(self, request, pk=None):
        """
        Passage automatique au niveau suivant, après validation par la direction.
        {"to_year": id, "mapping": {"<classe_source>": "<classe_cible>"},
         "repeaters": ["<id_élève>"], "repeat_mapping": {"<classe_source>": "<classe_même_niveau_cible>"}}
        """
        from apps.academics.models import Classroom
        from apps.students.models import Enrollment

        year = self.get_object()
        to_year = AcademicYear.objects.filter(pk=request.data.get("to_year")).first()
        if not to_year or to_year.pk == year.pk:
            raise ValidationError("Année de destination invalide.")
        mapping = {str(k): str(v) for k, v in request.data.get("mapping", {}).items()}
        repeat_mapping = {str(k): str(v) for k, v in request.data.get("repeat_mapping", {}).items()}
        repeaters = {str(s) for s in request.data.get("repeaters", [])}
        promoted = repeated = skipped = 0
        with transaction.atomic():
            for enr in Enrollment.objects.filter(year=year, status="active").select_related("classroom"):
                repeating = str(enr.student_id) in repeaters
                target_id = (repeat_mapping if repeating else mapping).get(str(enr.classroom_id))
                target = Classroom.objects.filter(pk=target_id, year=to_year).first() if target_id else None
                if target is None:
                    skipped += 1
                    continue
                Enrollment.objects.get_or_create(student=enr.student, year=to_year, defaults={"classroom": target})
                enr.status = "repeated" if repeating else "promoted"
                enr.save()
                repeated += repeating
                promoted += not repeating
        return Response({"promoted": promoted, "repeated": repeated, "skipped": skipped})


class PeriodViewSet(BaseViewSet):
    queryset = Period.objects.select_related("year")
    serializer_class = PeriodSerializer
    read_roles = EVERYONE
    write_roles = {ADMIN}
    filterset_fields = ["year"]


class AuditLogViewSet(ReadOnlyMixin, BaseViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    read_roles = {ADMIN, INSPECTOR}
    filterset_fields = ["action", "model", "username", "role"]
    search_fields = ["object_repr", "object_id", "reason", "username"]


class DashboardStatsView(APIView):
    """Filtres: year, period, cycle, classroom, subject, sex, teacher."""

    permission_classes = [RolePermission]
    read_roles = {ADMIN, SECRETARY, INSPECTOR, ACCOUNTANT}

    def get(self, request):
        include_finance = request.user.is_superuser or request.user.role in (ADMIN, ACCOUNTANT, INSPECTOR)
        data = dashboard_stats(request.query_params, include_finance=include_finance)
        if request.user.role == ACCOUNTANT:
            data = {"year": data.get("year"), "kpis": data.get("kpis"), "finance": data.get("finance")}
        return Response(data)


class StatsReportPdfView(APIView):
    permission_classes = [RolePermission]
    read_roles = {ADMIN, INSPECTOR}

    def get(self, request):
        from .pdf import stats_report_pdf

        stats = dashboard_stats(request.query_params, include_finance=True)
        resp = HttpResponse(stats_report_pdf(stats), content_type="application/pdf")
        resp["Content-Disposition"] = 'inline; filename="rapport-statistique.pdf"'
        return resp


def dashboard_page(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if request.user.is_access_expired:
        logout(request)
        return redirect("login")
    from apps.students.scope import scoped_students

    user = request.user
    ctx = {"role": user.role, "is_analyst": user.role in (ADMIN, SECRETARY, INSPECTOR, ACCOUNTANT) or user.is_superuser}
    if user.role in (PARENT, STUDENT):
        ctx["children"] = [
            {"student": s, "enrollment": s.current_enrollment()} for s in scoped_students(user)
        ]
    if user.role == TEACHER:
        from apps.academics.scope import visible_classrooms

        ctx["classes"] = visible_classrooms(user).select_related("year", "level")
    return render(request, "dashboard.html", ctx)
