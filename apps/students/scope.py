from apps.accounts.models import Role

from .models import Student


def scoped_students(user):
    """Élèves que l'utilisateur a le droit de voir."""
    qs = Student.objects.all()
    if user.is_superuser or user.role in (Role.ADMIN, Role.SECRETARY, Role.INSPECTOR, Role.ACCOUNTANT):
        return qs
    if user.role == Role.TEACHER:
        from apps.academics.scope import visible_classrooms

        return qs.filter(
            enrollments__classroom__in=visible_classrooms(user), enrollments__status="active"
        ).distinct()
    if user.role == Role.PARENT:
        return qs.filter(guardians__user=user).distinct()
    if user.role == Role.STUDENT:
        return qs.filter(user=user)
    return qs.none()
