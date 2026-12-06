from django.urls import path
from . import views

app_name = "website"
urlpatterns = [
    # Site piblik
    path("", views.page_publique, name="accueil"),
    path("p/<slug:slug>/", views.page_publique, name="page"),
    # Panel: site vitrine
    path("panel/website/", views.site_vitrine, name="vitrine"),
    path("panel/website/templates/", views.templates_liste, name="templates"),
    path("panel/website/pages/", views.pages_liste, name="pages"),
    path("panel/website/pages/<int:pk>/editer/", views.page_editer, name="page_editer"),
    path("panel/website/pages/<int:pk>/supprimer/", views.page_supprimer, name="page_supprimer"),
    path("panel/website/pages/<int:pk>/preview/", views.site_preview, name="preview"),
    # Builder
    path("panel/website/builder/<int:pk>/", views.builder, name="builder"),
    path("panel/website/builder/<int:page_pk>/sections/ajouter/", views.section_ajouter, name="section_ajouter"),
    path("panel/website/sections/<int:pk>/editer/", views.section_editer, name="section_editer"),
    path("panel/website/sections/<int:pk>/dupliquer/", views.section_dupliquer, name="section_dupliquer"),
    path("panel/website/sections/<int:pk>/supprimer/", views.section_supprimer, name="section_supprimer"),
    path("panel/website/sections/<int:pk>/visible/", views.section_bascule_visible, name="section_visible"),
    path("panel/website/sections/<int:pk>/deplacer/<str:direction>/", views.section_deplacer, name="section_deplacer"),
    # Versions
    path("panel/website/builder/<int:page_pk>/versions/", views.versions_liste, name="versions"),
    path("panel/website/builder/<int:page_pk>/versions/nouveau/", views.version_creer, name="version_creer"),
    # Header / Footer / Slider / Sections / Design / Media / SEO
    path("panel/website/header/", views.header_editer, name="header"),
    path("panel/website/footer/", views.footer_editer, name="footer"),
    path("panel/website/sliders/", views.sliders_liste, name="sliders"),
    path("panel/website/sections/", views.sections_liste, name="sections"),
    path("panel/website/design/", views.design_editer, name="design"),
    path("panel/website/media/", views.media_liste, name="media"),
    path("panel/website/seo/", views.seo_liste, name="seo"),
]
