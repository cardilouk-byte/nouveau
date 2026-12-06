from django.urls import path
from . import views

app_name = "notifications"
urlpatterns = [
    path("", views.liste, name="liste"),
    path("<int:pk>/lu/", views.marke_lu, name="marke_lu"),
]
