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
        for t in TEMPLATES_BASE:
            defaults = {k: v for k, v in t.items() if k not in ("slug", "primaire", "secondaire")}
            defaults["couleur_primaire"] = t.get("primaire", cls._meta.get_field("couleur_primaire").default)
            defaults["couleur_secondaire"] = t.get("secondaire", cls._meta.get_field("couleur_secondaire").default)
            cls.objects.get_or_create(slug=t["slug"], defaults=defaults)

    def __str__(self):
        return self.nom


class SitePage(models.Model):
    STATUTS = [("BROUILLON", "Brouillon"), ("PREPROD", "Préproduction"), ("PUBLIE", "Publiée")]
    titre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    template = models.ForeignKey(TemplateSite, null=True, blank=True, on_delete=models.SET_NULL)
    statut = models.CharField(max_length=12, choices=STATUTS, default="BROUILLON")
    visible_menu = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)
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
    config = models.JSONField(default=dict, blank=True)
    ordre = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)
    animation = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["ordre"]

    def save(self, *args, **kwargs):
        if self.ordre == 0:
            self.ordre = (SiteSection.objects.filter(page=self.page).count() + 1)
        super().save(*args, **kwargs)

    @property
    def template_name(self):
        """Modèl HTML seksyon an selon tip li."""
        return "website/sections/" + self.type_section.lower() + ".html"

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
    menu = models.JSONField(default=list, blank=True)
    reseaux = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Configuration Header"

    @classmethod
    def charger(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class FooterConfig(models.Model):
    description = models.TextField(blank=True, default="Une plateforme intelligente pour gérer, analyser et préserver la mémoire de votre établissement scolaire.")
    colonnes = models.JSONField(default=list, blank=True)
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
                "couleur_primaire": "#0F172A", "couleur_secondaire": "#2563EB",
                "couleur_fond": "#FCFCFD", "couleur_texte": "#0F172A",
                "police_titres": "'Inter','Segoe UI',system-ui,sans-serif",
                "police_texte": "'Inter','Segoe UI',system-ui,sans-serif",
                "taille_base": "18px", "arrondi": "18px",
                "ombre": "0 20px 50px -30px rgba(15,23,42,.45)",
                "espacement": "24px", "largeur_max": "1400px", "mode_sombre": False,
            }})
        if created:
            cls.objects.exclude(pk=obj.pk).update(actif=False)
        return obj


class MediaItem(models.Model):
    TYPES = [("IMAGE", "Image"), ("VIDEO", "Vidéo"), ("DOC", "Document"), ("ICONE", "Icône")]
    titre = models.CharField(max_length=200)
    fichier = models.FileField(upload_to="website/media/")
    type = models.CharField(max_length=6, choices=TYPES, default="IMAGE")
    cree_le = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.titre


class VersionPage(models.Model):
    """Version History: chak gwo modifikasyon = yon vèsyon, ou ka rollback."""
    page = models.ForeignKey(SitePage, on_delete=models.CASCADE, related_name="versions")
    note = models.CharField(max_length=250, blank=True)
    snapshot = models.JSONField(default=dict)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]

    @classmethod
    def capturer(cls, page, user=None, note=""):
        data = {
            "titre": page.titre, "slug": page.slug, "statut": page.statut,
            "meta_titre": page.meta_titre, "meta_description": page.meta_description,
            "sections": [
                {"type": s.type_section, "titre": s.titre, "config": s.config,
                 "ordre": s.ordre, "visible": s.visible, "animation": s.animation}
                for s in page.sections.all()
            ],
        }
        return cls.objects.create(page=page, note=note, snapshot=data, cree_par=user)

    def restaurer(self, user=None):
        page = self.page
        page.titre = self.snapshot.get("titre", page.titre)
        page.meta_titre = self.snapshot.get("meta_titre", page.meta_titre)
        page.meta_description = self.snapshot.get("meta_description", page.meta_description)
        page.save()
        page.sections.all().delete()
        for s in self.snapshot.get("sections", []):
            SiteSection.objects.create(page=page, type_section=s["type"], titre=s.get("titre", ""),
                                       config=s.get("config", {}), ordre=s.get("ordre", 0),
                                       visible=s.get("visible", True), animation=s.get("animation", {}))
        from audit.services import tracer
        tracer(user, "RESTAURE_VERSION", "SitePage " + page.slug, "Version #" + str(self.pk))
