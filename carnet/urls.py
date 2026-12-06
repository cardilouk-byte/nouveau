from django.urls import path
from . import views

app_name = "carnet"
urlpatterns = [
    path("<int:pk>/", views.carnet_detail, name="detail"),
    path("<int:pk>/modifier/", views.modifier_couverture, name="modifier_couverture"),
    path("<int:pk>/pages/ajouter/", views.ajouter_page, name="ajouter_page"),
    path("pages/<int:pk>/supprimer/", views.supprimer_page, name="supprimer_page"),
    path("<int:pk>/pdf/", views.carnet_pdf, name="pdf"),
    path("<int:pk>/verifier/", views.verifier_carnet, name="verifier"),
]
