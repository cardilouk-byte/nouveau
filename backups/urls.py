from django.urls import path
from . import views

app_name = "backups"
urlpatterns = [
    path("panel/backups/design/", views.design_backups, name="design"),
    path("panel/backups/system/", views.system_backups, name="system"),
]
