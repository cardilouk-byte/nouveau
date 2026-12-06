from django.contrib import admin
from .models import JournalAudit


@admin.register(JournalAudit)
class JournalAuditAdmin(admin.ModelAdmin):
    list_display = ("action", "objet", "utilisateur", "date", "adresse_ip")
    list_filter = ("action", "date")
    search_fields = ("objet", "detail")

    # Pèsonèl pa gen dwa efasé tras yo
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def get_actions(self, request):
        actions = super().get_actions(request)
        if "delete_selected" in actions:
            del actions["delete_selected"]
        return actions
