from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    # Site vitrine piblik
    path("", include("website.urls")),
    # Gestyon lekòl
    path("eleves/", include("eleves.urls")),
    path("carnet/", include("carnet.urls")),
    path("finances/", include("finances.urls")),
    path("notifications/", include("notifications.urls")),
    # Panel administrasyon (chak onglet = yon paj ak pwòp URL l)
    path("", include("configuration.urls")),
    path("", include("backups.urls")),
    path("", include("audit.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
