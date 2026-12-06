from .models import JournalAudit


def tracer(user, action, objet="", detail=""):
    """Rejiste yon operasyon enpòtan nan jounal audit la."""
    return JournalAudit.objects.create(
        utilisateur=user if getattr(user, "is_authenticated", False) else None,
        action=action, objet=objet, detail=detail,
    )
