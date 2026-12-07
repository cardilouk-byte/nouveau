from rest_framework import serializers

from apps.core.api import check_open

from .models import Enrollment, Guardian, Student, StudentDocument, Transfer


class GuardianSerializer(serializers.ModelSerializer):
    class Meta:
        model = Guardian
        fields = "__all__"


class EnrollmentSerializer(serializers.ModelSerializer):
    classroom_name = serializers.CharField(source="classroom.name", read_only=True)
    year_name = serializers.CharField(source="year.name", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "student", "student_name", "classroom", "classroom_name", "year", "year_name", "date", "status"]
        read_only_fields = ["year"]

    def validate(self, attrs):
        classroom = attrs.get("classroom") or getattr(self.instance, "classroom", None)
        check_open(classroom.year)
        if self.instance is None:
            if Enrollment.objects.filter(student=attrs["student"], year=classroom.year).exists():
                raise serializers.ValidationError("Cet élève est déjà inscrit pour cette année.")
            active = Enrollment.objects.filter(classroom=classroom, status="active").count()
            if active >= classroom.capacity:
                raise serializers.ValidationError("La capacité de la classe est atteinte.")
        return attrs


class StudentSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    classroom = serializers.SerializerMethodField()
    guardians = GuardianSerializer(many=True, read_only=True)

    class Meta:
        model = Student
        fields = [
            "id", "matricule", "first_name", "last_name", "full_name", "sex", "birth_date", "birth_place",
            "address", "commune", "phone", "photo", "status", "notes", "user", "classroom", "guardians",
        ]
        read_only_fields = ["matricule"]

    def get_classroom(self, obj):
        enrollment = obj.current_enrollment()
        if not enrollment:
            return None
        return {"id": str(enrollment.classroom_id), "name": enrollment.classroom.name, "year": enrollment.year.name}


class StudentLiteSerializer(serializers.ModelSerializer):
    """Vue réduite (professeurs, élèves, parents) sans données administratives sensibles."""

    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Student
        fields = ["id", "matricule", "first_name", "last_name", "full_name", "sex", "photo", "status"]


class TransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transfer
        fields = "__all__"
        read_only_fields = ["approved_by"]


class StudentDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentDocument
        fields = "__all__"
        read_only_fields = ["uploaded_by"]
