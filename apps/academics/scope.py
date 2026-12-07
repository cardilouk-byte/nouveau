from django.db.models import Q

from apps.accounts.models import Role

from .models import Classroom


def visible_classrooms(user):
    """Classes visibles par l'utilisateur (le professeur ne voit que les siennes)."""
    qs = Classroom.objects.all()
    if user.is_superuser or user.role in (Role.ADMIN, Role.SECRETARY, Role.INSPECTOR, Role.ACCOUNTANT):
        return qs
    if user.role == Role.TEACHER:
        return qs.filter(Q(class_subjects__teacher=user) | Q(homeroom_teacher=user)).distinct()
    return qs.none()
