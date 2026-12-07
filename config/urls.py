from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token

from apps.core.views import dashboard_page
from apps.students.views import verify_document

admin.site.site_header = "Smart School Archive"
admin.site.site_title = "Smart School Archive"
admin.site.index_title = "Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("tableau/", dashboard_page, name="dashboard"),
    path("verify/<uuid:token>/", verify_document, name="verify"),
    path("api/auth/token/", obtain_auth_token, name="api-token"),
    path("api/", include("config.api")),
    # Gestyon lekòl
    path("eleves/", include("eleves.urls")),
    path("carnet/", include("carnet.urls")),
    path("finances/", include("finances.urls")),
    path("notifications/", include("notifications.urls")),
    # Panel administrasyon (chak onglet = yon paj ak pwòp URL l)
    path("", include("configuration.urls")),
    path("", include("backups.urls")),
    path("", include("audit.urls")),
    # Site vitrine piblik
    path("", include("website.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
