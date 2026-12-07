from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import ADMIN, INSPECTOR, RolePermission
from apps.core.middleware import client_ip
from apps.core.models import AuditLog
from apps.grading.services import risk_students

from .services import ask


class AskView(APIView):
    """POST {"question": "..."} -> analyse en lecture seule, journalisée."""

    permission_classes = [RolePermission]
    write_roles = {ADMIN, INSPECTOR}

    def post(self, request):
        question = (request.data.get("question") or "").strip()
        if not question:
            raise ValidationError("Question vide.")
        result = ask(question[:500])
        AuditLog.objects.create(
            user=request.user, username=request.user.username, role=request.user.role, action="ai_query",
            model="ai.assistant", new_value={"question": question[:500], "intent": result["intent"], "source": result["source"]},
            ip_address=client_ip(request),
        )
        return Response(result)


class RisksView(APIView):
    """Détection des risques scolaires (moyenne en baisse, absences)."""

    permission_classes = [RolePermission]
    read_roles = {ADMIN, INSPECTOR}

    def get(self, request):
        rows = risk_students()
        return Response({"count": len(rows), "results": rows})
