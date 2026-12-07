from django.db import transaction
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import ADMIN, INSPECTOR, PARENT, SECRETARY, STUDENT, TEACHER
from apps.academics.models import Classroom
from apps.academics.scope import visible_classrooms
from apps.core.api import BaseViewSet
from apps.students.scope import scoped_students

from .models import Attendance, DisciplineRecord
from .serializers import AttendanceSerializer, DisciplineSerializer


class AttendanceViewSet(BaseViewSet):
    queryset = Attendance.objects.select_related("student", "classroom")
    serializer_class = AttendanceSerializer
    read_roles = {ADMIN, SECRETARY, TEACHER, INSPECTOR, PARENT, STUDENT}
    write_roles = {ADMIN, SECRETARY, TEACHER}
    action_roles = {"bulk": {ADMIN, SECRETARY, TEACHER}}
    filterset_fields = ["student", "classroom", "date", "status", "justified"]
    ordering_fields = ["date"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == TEACHER:
            return qs.filter(classroom__in=visible_classrooms(user))
        return qs.filter(student__in=scoped_students(user))

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)

    @action(detail=False, methods=["post"])
    def bulk(self, request):
        """Appel de classe : {"classroom": id, "date": "2026-12-07", "records": [{"student": id, "status": "absent"}]}"""
        classroom = Classroom.objects.filter(pk=request.data.get("classroom")).first()
        date = request.data.get("date")
        if not classroom or not date:
            raise ValidationError("classroom et date sont obligatoires.")
        errors = []
        with transaction.atomic():
            for row in request.data.get("records", []):
                existing = Attendance.objects.filter(student=row.get("student"), date=date).first()
                ser = AttendanceSerializer(
                    existing, data={"classroom": str(classroom.pk), "date": date, **row},
                    partial=existing is not None, context={"request": request},
                )
                if ser.is_valid():
                    ser.save(recorded_by=request.user)
                else:
                    errors.append({"student": row.get("student"), "errors": ser.errors})
            if errors:
                transaction.set_rollback(True)
        if errors:
            return Response({"errors": errors}, status=400)
        return Response({"saved": len(request.data.get("records", []))})


class DisciplineViewSet(BaseViewSet):
    queryset = DisciplineRecord.objects.select_related("student")
    serializer_class = DisciplineSerializer
    read_roles = {ADMIN, SECRETARY, TEACHER, INSPECTOR, PARENT}
    write_roles = {ADMIN, SECRETARY, TEACHER}
    filterset_fields = ["student", "kind", "date"]

    def get_queryset(self):
        return super().get_queryset().filter(student__in=scoped_students(self.request.user))

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)
