from .audit import set_context


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class AuditContextMiddleware:
    """Mémorise utilisateur / IP / motif pour le journal d'audit (admin et pages web)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_context(getattr(request, "user", None), client_ip(request), request.headers.get("X-Audit-Reason", ""))
        try:
            return self.get_response(request)
        finally:
            set_context(None, None, "")
