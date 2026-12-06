import json

from django.conf import settings
from django.db import models
from .templates_data import TEMPLATES_BASE, TYPES_SECTION


class TemplateSite(models.Model):
    slug = models.SlugField(max_length=60, unique=True)
    nom = models.CharField(max_length=120)
    description = models.CharField(max_length=250, blank=True)
    couleur_primaire = models.CharField(max_length=7, default="#1a2a6c")
    couleur_secondaire = models.CharField(max_length=7, default="#b8860b")
    hero = models.CharField(max_length=30, default="plein-ecran")
    police = models.CharField(max_length=120, blank=True)
    aktif = models.BooleanField(default=True)

    @classmethod
    def seed(cls):
        """Kreye 20 modèl yo si bazdone a vid."""
        for t in TEMPLATES_BASE:
            cls.objects.get_or_create(slug=t["slug"], defaults=t)


class SitePage(models.Model):
    STATUTS = [("BROUILLON", "Brouillon"), ("PREPROD", "Préproduction"), ("PUBLIE", "Publiée")]
    titre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    template = models.ForeignKey(TemplateSite, null=True, blank=True, on_delete=models.SET_NULL)
    statut = models.CharField(max_length=12, choices=STATUTS, default="BROUILLON")
    visible_menu = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)
    # SEO
    meta_titre = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    og_image = models.ImageField(upload_to="website/og/", blank=True, null=True)

    class Meta:
        ordering = ["ordre", "titre"]

    def __str__(self):
        return self.titre


class SiteSection(models.Model):
    page = models.ForeignKey(SitePage, on_delete=models.CASCADE, related_name="sections")
    type_section = models.CharField(max_length=15, choices=TYPES_SECTION, default="TEXTE")
    titre = models.CharField(max_length=200, blank=True)
    # Konfigirasyon konplè seksyon an (JSON): tit, sous-tit, bouton, imaj, atizana...
    config = models.JSONField(default=dict, blank=True)
    ordre = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)
    # Motion Studio
    animation = models.JSONField(default=dict, blank=True)  # {"type":"fade-in","duree":800,"delai":0}

    class Meta:
        ordering = ["ordre"]

    def __str__(self):
        return str(self.page) + " — " + self.get_type_section_display()


class HeaderConfig(models.Model):
    logo = models.ImageField(upload_to="website/header/", blank=True, null=True)
    nom_site = models.CharField(max_length=200, default="Smart School Archive")
    sous_titre = models.CharField(max_length=200, blank=True, default="L'avenir de la gestion scolaire commence ici.")
    sticky = models.BooleanField(default=True)
    transparent = models.BooleanField(default=False)
    glass = models.BooleanField(default=True)
    bouton_connexion = models.BooleanField(default=True)
    bouton_inscription = models.BooleanField(default=False)
    barre_annonce = models.CharField(max_length=250, blank=True)
    menu = models.JSONField(default=list, blank=True)  # [{"label":"Accueil","url":"/"}]
    reseaux = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Configuration Header"

    @classmethod
    def charger(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class FooterConfig(models.Model):
    description = models.TextField(blank=True, default="Une plateforme intelligente pour gérer, analyser et préserver la mémoire de votre établissement scolaire.")
    colonnes = models.JSONField(default=list, blank=True)  # [{"titre":"Liens","liens":[{"label":"x","url":"y"}]}]
    reseaux = models.JSONField(default=dict, blank=True)
    newsletter = models.BooleanField(default=True)
    copyright = models.CharField(max_length=200, default="© Smart School Archive")
    mentions_legales_url = models.CharField(max_length=200, blank=True)
    confidentialite_url = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Configuration Footer"

    @classmethod
    def charger(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class DesignSystem(models.Model):
    nom = models.CharField(max_length=120, default="Design par défaut")
    actif = models.BooleanField(default=True)
    config = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Design System"

    @classmethod
    def charger(cls):
        obj, created = cls.objects.get_or_create(pk=1, defaults={
            "config": {
                "couleur_primaire": "#1a2a6c", "couleur_secondaire": "#b8860b",
                "couleur_fond": "#ffffff", "couleur_texte": "#111827",
                "police_titres": "Georgia, serif", "police_texte": "'Segoe UI', sans-serif",
                "taille_base": "16px", "arrondi": "16px", "ombre": "0 10px 30px rgba(0,0,0,.12)",
                "espacement": "24px", "largeur_max": "1200px", "mode_sombre": False,
            }})
        if created:
            cls.objects.exclude(pk=obj.pk).update(actif=False)
        return obj
