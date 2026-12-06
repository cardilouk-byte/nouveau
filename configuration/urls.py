from django.urls import path
from . import views

app_name = "configuration"
urlpatterns = [
    path("panel/configuration/", views.index, name="index"),
    path("panel/configuration/<slug:slug>/", views.kategori, name="kategori"),
    path("panel/configuration/param/<int:pk>/supprimer/", views.parametre_supprimer, name="param_supprimer"),
]
