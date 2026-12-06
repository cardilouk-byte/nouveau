from django.conf import settings
from django.db import models


class CategorieConfig:
    """Kategori paramèt — chak gen pwòp paj li nan panel la."""
    CATEGORIES = [
        ("etablissement", "🏫 Configuration de l'établissement"),
        ("site", "🌐 Configuration du site vitrine"),
        ("design", "🎨 Configuration du design"),
        ("animations", "✨ Configuration des animations"),
        ("academique", "📚 Configuration académique"),
        ("utilisateurs", "👥 Configuration des utilisateurs"),
        ("presences", "🕐 Configuration des présences"),
        ("financiere", "💰 Configuration financière"),
        ("ia", "🤖 Configuration de l'IA"),
        ("notifications", "🔔 Configuration des notifications"),
        ("sauvegardes", "💾 Configuration des sauvegardes"),
        ("securite", "🛡️ Configuration de la sécurité"),
        ("linguistique", "🌍 Configuration linguistique"),
        ("seo", "🔍 Configuration SEO"),
        ("technique", "🔧 Configuration technique"),
    ]


class Parametre(models.Model):
    """Tout paramèt sistèm nan: santralize, nan bazdone, ak istorik."""
    categorie = models.CharField(max_length=30, db_index=True)
    cle = models.CharField(max_length=100)
    valeur = models.TextField(blank=True)
    description = models.CharField(max_length=250, blank=True)
    sensible = models.BooleanField(default=False)  # mande validasyon anvan aplikasyon
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL)
    modifie_le = models.DateTimeField(auto_now=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("categorie", "cle")
        ordering = ["cle"]

    def __str__(self):
        return self.categorie + "." + self.cle + " = " + (self.valeur[:40] if not self.sensible else "***")

    @staticmethod
    def valeur_de(categorie, cle, defaut=""):
        p = Parametre.objects.filter(categorie=categorie, cle=cle).first()
        return p.valeur if p else defaut
