from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.api import BaseViewSet

from .models import Role, User
from .permissions import ADMIN, SECRETARY
from .serializers import UserSerializer


class UserViewSet(BaseViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    read_roles = {ADMIN, SECRETARY}
    write_roles = {ADMIN}
    filterset_fields = ["role", "is_active"]
    search_fields = ["username", "first_name", "last_name", "email"]
    # "me" est accessible à tout utilisateur connecté
    action_roles = {"me": {r.value for r in Role}}

    @action(detail=False, methods=["get"])
    def me(self, request):
        return Response(UserSerializer(request.user).data)
