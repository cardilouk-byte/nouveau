from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers, viewsets

from apps.accounts.permissions import RolePermission

from .audit import set_context
from .middleware import client_ip


class BaseViewSet(viewsets.ModelViewSet):
    """Base de tous les viewsets : permissions par rôle + contexte d'audit."""

    permission_classes = [RolePermission]
    read_roles = set()
    write_roles = set()
    action_roles = {}

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        set_context(request.user, client_ip(request), request.headers.get("X-Audit-Reason", ""))


class ReadOnlyMixin:
    http_method_names = ["get", "head", "options"]


def check_open(year):
    """Refuse les modifications sur une année clôturée."""
    try:
        year.ensure_open()
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.messages)
