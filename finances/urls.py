from django.urls import path
from . import views

app_name = "finances"
urlpatterns = [
    path("eleve/<int:eleve_pk>/paiement/nouveau/", views.nouveau_paiement, name="nouveau_paiement"),
    path("eleve/<int:eleve_pk>/situation/", views.situation_financiere, name="situation"),
]
