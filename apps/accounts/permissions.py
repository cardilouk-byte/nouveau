from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role

ADMIN = Role.ADMIN
TEACHER = Role.TEACHER
SECRETARY = Role.SECRETARY
ACCOUNTANT = Role.ACCOUNTANT
PARENT = Role.PARENT
STUDENT = Role.STUDENT
INSPECTOR = Role.INSPECTOR


class RolePermission(BasePermission):
    """
    Chaque vue déclare:
      read_roles    -> rôles autorisés en lecture
      write_roles   -> rôles autorisés en écriture
      action_roles  -> {"nom_action": {rôles}} pour les actions personnalisées
    L'administrateur est toujours autorisé. Un accès inspecteur expiré est refusé.
    """

    message = "Vous n'avez pas la permission d'effectuer cette opération."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_access_expired:
            self.message = "Votre accès temporaire a expiré."
            return False
        if user.is_superuser or user.role == Role.ADMIN:
            return True
        action_roles = getattr(view, "action_roles", {})
        action = getattr(view, "action", None)
        if action in action_roles:
            roles = action_roles[action]
        elif request.method in SAFE_METHODS:
            roles = getattr(view, "read_roles", set())
        else:
            roles = getattr(view, "write_roles", set())
        return user.role in roles
