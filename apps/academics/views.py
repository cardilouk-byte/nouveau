from apps.accounts.permissions import ACCOUNTANT, ADMIN, INSPECTOR, PARENT, SECRETARY, STUDENT, TEACHER
from apps.core.api import BaseViewSet

from .models import Classroom, ClassSubject, Level, Subject
from .scope import visible_classrooms
from .serializers import ClassroomSerializer, ClassSubjectSerializer, LevelSerializer, SubjectSerializer

READ = {ADMIN, SECRETARY, TEACHER, INSPECTOR, ACCOUNTANT, PARENT, STUDENT}


class LevelViewSet(BaseViewSet):
    queryset = Level.objects.all()
    serializer_class = LevelSerializer
    read_roles = READ
    write_roles = {ADMIN}
    filterset_fields = ["cycle"]


class SubjectViewSet(BaseViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    read_roles = READ
    write_roles = {ADMIN, SECRETARY}
    search_fields = ["name", "code"]


class ClassroomViewSet(BaseViewSet):
    queryset = Classroom.objects.select_related("level", "year")
    serializer_class = ClassroomSerializer
    read_roles = READ
    write_roles = {ADMIN, SECRETARY}
    filterset_fields = ["year", "level", "level__cycle"]
    search_fields = ["name", "room"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role in (PARENT, STUDENT):
            return qs.filter(enrollments__student__in=_own_students(user)).distinct()
        return qs.filter(pk__in=visible_classrooms(user).values("pk"))


class ClassSubjectViewSet(BaseViewSet):
    queryset = ClassSubject.objects.select_related("classroom", "subject", "teacher")
    serializer_class = ClassSubjectSerializer
    read_roles = {ADMIN, SECRETARY, TEACHER, INSPECTOR}
    write_roles = {ADMIN, SECRETARY}
    filterset_fields = ["classroom", "subject", "teacher", "classroom__year"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == TEACHER:
            return qs.filter(teacher=user)
        return qs


def _own_students(user):
    from apps.students.scope import scoped_students

    return scoped_students(user)
