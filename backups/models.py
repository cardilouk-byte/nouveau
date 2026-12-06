from django.conf import settings
from django.db import models


class DesignBackup(models.Model):
    """Tout aparans sit vitrine la: paj, seksyon, header, footer, design, templates."""
    nom = models.CharField(max_length=200)
    version = models.CharField(max_length=20, default="v1.0")
    donnees = models.JSONField(default=dict)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]

    def __str__(self):
        return self.nom + " (" + self.version + ")"

    @classmethod
    def capturer(cls, user, nom="", version=""):
        from website.models import (DesignSystem, FooterConfig, HeaderConfig,
                                    SitePage, TemplateSite)
        data = {
            "templates": [{"slug": t.slug, "nom": t.nom, "description": t.description,
                           "couleur_primaire": t.couleur_primaire,
                           "couleur_secondaire": t.couleur_secondaire,
                           "hero": t.hero, "police": t.police} for t in TemplateSite.objects.all()],
            "pages": [{
                "titre": p.titre, "slug": p.slug, "statut": p.statut, "ordre": p.ordre,
                "visible_menu": p.visible_menu, "meta_titre": p.meta_titre,
                "meta_description": p.meta_description,
                "sections": [{"type": s.type_section, "titre": s.titre, "config": s.config,
                              "ordre": s.ordre, "visible": s.visible, "animation": s.animation}
                             for s in p.sections.all()],
            } for p in SitePage.objects.all()],
            "header": {"nom_site": HeaderConfig.charger().nom_site,
                       "sous_titre": HeaderConfig.charger().sous_titre,
                       "menu": HeaderConfig.charger().menu},
            "footer": {"description": FooterConfig.charger().description,
                       "colonnes": FooterConfig.charger().colonnes,
                       "copyright": FooterConfig.charger().copyright},
            "design": DesignSystem.charger().config,
        }
        if not nom:
            nom = "Design " + (version or "")
        return cls.objects.create(nom=nom, version=version or "v1.0", donnees=data, cree_par=user)

    def restaurer(self, user=None):
        from django.utils.text import slugify
        from website.models import (DesignSystem, FooterConfig, HeaderConfig,
                                    SitePage, SiteSection, TemplateSite)
        for t in self.donnees.get("templates", []):
            TemplateSite.objects.update_or_create(slug=t["slug"], defaults=t)
        for p in self.donnees.get("pages", []):
            page, _ = SitePage.objects.get_or_create(slug=p["slug"], defaults={"titre": p["titre"]})
            page.titre = p["titre"]; page.statut = p.get("statut", page.statut)
            page.ordre = p.get("ordre", 0); page.visible_menu = p.get("visible_menu", True)
            page.meta_titre = p.get("meta_titre", ""); page.meta_description = p.get("meta_description", "")
            page.save()
            page.sections.all().delete()
            for s in p.get("sections", []):
                SiteSection.objects.create(page=page, type_section=s["type"], titre=s.get("titre", ""),
                                           config=s.get("config", {}), ordre=s.get("ordre", 0),
                                           visible=s.get("visible", True), animation=s.get("animation", {}))
        h = self.donnees.get("header", {})
        if h:
            H = HeaderConfig.charger()
            H.nom_site = h.get("nom_site", H.nom_site); H.sous_titre = h.get("sous_titre", H.sous_titre)
            H.menu = h.get("menu", H.menu); H.save()
        f = self.donnees.get("footer", {})
        if f:
            F = FooterConfig.charger()
            F.description = f.get("description", F.description)
            F.colonnes = f.get("colonnes", F.colonnes); F.copyright = f.get("copyright", F.copyright); F.save()
        d = self.donnees.get("design")
        if d:
            D = DesignSystem.charger(); D.config = d; D.save()
        from audit.services import tracer
        tracer(user, "RESTAURE_DESIGN", self.nom)


class SystemBackup(models.Model):
    """Done sistèm nan: metadata + dump bazdone a nan disk la."""
    nom = models.CharField(max_length=200)
    fichier = models.FileField(upload_to="backups/system/", blank=True, null=True)
    taille_octets = models.BigIntegerField(default=0)
    integrity_ok = models.BooleanField(default=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]
