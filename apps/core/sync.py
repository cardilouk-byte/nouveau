"""
Synchronisation local <-> cloud (mode offline-first).

GET  /api/sync/pull/?since=<ISO>&models=students,attendance
POST /api/sync/push/  {"changes": [{"model": "attendance", "client_updated_at": "...", "record": {...id...}}]}

Règle de conflit : dernière écriture gagnante, comparée à updated_at côté serveur.
Les suppressions sont renvoyées via le journal d'audit (action = delete).
"""
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import ADMIN, SECRETARY, TEACHER, RolePermission

from .audit import set_context
from .middleware import client_ip
from .models import AuditLog


def _with_id(base):
    return type(base.__name__ + "Sync", (base,), {"id": serializers.UUIDField()})


def registry():
    from apps.academics.models import Classroom, ClassSubject, Level, Subject
    from apps.academics.serializers import (
        ClassroomSerializer, ClassSubjectSerializer, LevelSerializer, SubjectSerializer,
    )
    from apps.attendance.models import Attendance
    from apps.attendance.serializers import AttendanceSerializer
    from apps.grading.models import Evaluation, Grade
    from apps.grading.serializers import EvaluationSerializer, GradeSerializer
    from apps.students.models import Enrollment, Student
    from apps.students.serializers import EnrollmentSerializer, StudentSerializer

    from .models import AcademicYear, Period
    from .serializers import AcademicYearSerializer, PeriodSerializer

    return {
        "years": (AcademicYear, AcademicYearSerializer),
        "periods": (Period, PeriodSerializer),
        "levels": (Level, LevelSerializer),
        "subjects": (Subject, SubjectSerializer),
        "classrooms": (Classroom, ClassroomSerializer),
        "class_subjects": (ClassSubject, ClassSubjectSerializer),
        "students": (Student, StudentSerializer),
        "enrollments": (Enrollment, EnrollmentSerializer),
        "evaluations": (Evaluation, EvaluationSerializer),
        "grades": (Grade, GradeSerializer),
        "attendance": (Attendance, AttendanceSerializer),
    }


PUSHABLE = {
    "attendance": ({ADMIN, SECRETARY, TEACHER}, "recorded_by"),
    "grades": ({ADMIN, TEACHER}, "entered_by"),
}


def _scope(user, name, qs):
    from apps.academics.scope import visible_classrooms
    from apps.students.scope import scoped_students

    if user.is_superuser or user.role in (ADMIN, SECRETARY):
        return qs
    # professeur : uniquement ses classes
    if name == "students":
        return qs.filter(pk__in=scoped_students(user).values("pk"))
    if name == "enrollments":
        return qs.filter(classroom__in=visible_classrooms(user))
    if name == "classrooms":
        return qs.filter(pk__in=visible_classrooms(user).values("pk"))
    if name == "class_subjects":
        return qs.filter(teacher=user)
    if name == "evaluations":
        return qs.filter(class_subject__teacher=user)
    if name == "grades":
        return qs.filter(evaluation__class_subject__teacher=user)
    if name == "attendance":
        return qs.filter(classroom__in=visible_classrooms(user))
    return qs


class SyncPullView(APIView):
    permission_classes = [RolePermission]
    read_roles = {ADMIN, SECRETARY, TEACHER}

    def get(self, request):
        set_context(request.user, client_ip(request))
        since = parse_datetime(request.query_params.get("since", "") or "")
        reg = registry()
        wanted = [m for m in request.query_params.get("models", "").split(",") if m] or list(reg)
        server_time = timezone.now()
        out, labels = {}, []
        for name in wanted:
            if name not in reg:
                raise ValidationError(f"Modèle inconnu: {name}")
            model, ser = reg[name]
            qs = _scope(request.user, name, model.objects.all())
            if since:
                qs = qs.filter(updated_at__gt=since)
            out[name] = ser(qs, many=True, context={"request": request}).data
            labels.append(model._meta.label)
        deleted = []
        if since:
            deleted = list(
                AuditLog.objects.filter(action="delete", created_at__gt=since, model__in=labels)
                .values("model", "object_id", "created_at")
            )
        return Response({"server_time": server_time, "changes": out, "deleted": deleted})


class SyncPushView(APIView):
    permission_classes = [RolePermission]
    read_roles = set()
    write_roles = {ADMIN, SECRETARY, TEACHER}

    def post(self, request):
        set_context(request.user, client_ip(request), "sync")
        reg = registry()
        applied, conflicts, errors = [], [], []
        for change in request.data.get("changes", []):
            name = change.get("model")
            record = change.get("record") or {}
            if name not in PUSHABLE:
                errors.append({"model": name, "id": record.get("id"), "error": "Modèle non synchronisable en écriture."})
                continue
            roles, actor_field = PUSHABLE[name]
            if not (request.user.is_superuser or request.user.role in roles):
                errors.append({"model": name, "id": record.get("id"), "error": "Permission refusée."})
                continue
            model, base_ser = reg[name]
            instance = model.objects.filter(pk=record.get("id")).first()
            client_ts = parse_datetime(change.get("client_updated_at", "") or "")
            if instance and client_ts and instance.updated_at > client_ts:
                conflicts.append({"model": name, "id": str(instance.pk), "server_updated_at": instance.updated_at})
                continue
            ser = _with_id(base_ser)(instance, data=record, partial=instance is not None, context={"request": request})
            if ser.is_valid():
                ser.save(**{actor_field: request.user})
                applied.append({"model": name, "id": record.get("id")})
            else:
                errors.append({"model": name, "id": record.get("id"), "error": ser.errors})
        return Response({"applied": applied, "conflicts": conflicts, "errors": errors, "server_time": timezone.now()})
