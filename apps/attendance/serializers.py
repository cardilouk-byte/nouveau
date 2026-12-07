from rest_framework import serializers

from apps.accounts.models import Role
from apps.academics.scope import visible_classrooms
from apps.students.models import Enrollment

from .models import Attendance, DisciplineRecord


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)

    class Meta:
        model = Attendance
        fields = ["id", "student", "student_name", "classroom", "date", "status", "minutes_late", "justified", "note", "updated_at"]

    def validate(self, attrs):
        student = attrs.get("student") or self.instance.student
        classroom = attrs.get("classroom") or self.instance.classroom
        user = self.context["request"].user
        if user.role == Role.TEACHER and not visible_classrooms(user).filter(pk=classroom.pk).exists():
            raise serializers.ValidationError("Vous ne gérez pas les présences de cette classe.")
        if not Enrollment.objects.filter(student=student, classroom=classroom, status="active").exists():
            raise serializers.ValidationError("Cet élève n'est pas inscrit dans cette classe.")
        if attrs.get("status", getattr(self.instance, "status", "present")) != "late":
            attrs["minutes_late"] = 0
        return attrs


class DisciplineSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)

    class Meta:
        model = DisciplineRecord
        fields = ["id", "student", "student_name", "date", "kind", "description", "sanction", "recorded_by"]
        read_only_fields = ["recorded_by"]
