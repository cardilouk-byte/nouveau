import io

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import models
from django.urls import reverse
from qrcode import make as make_qr


class Ecole(models.Model):
    """Idantite lekòl la — parèt sou kouvèti carnet la."""
    nom = models.CharField(max_length=200, verbose_name="Non lekòl")
    devise = models.CharField(max_length=200, blank=True,
        default="La Bergérie c'est l'excellence plus que la qualité!")
    adresse = models.CharField(max_length=250, blank=True)
    telephone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    logo = models.ImageField(upload_to="ecoles/logos/", blank=True, null=True)
    couleur_primaire = models.CharField(max_length=7, default="#1a2a6c")
    couleur_secondaire = models.CharField(max_length=7, default="#b8860b")

    class Meta:
        verbose_name = "Lekòl"

    def __str__(self):
        return self.nom


class AnneeAcademique(models.Model):
    STATUTS = [
        ("ACTIVE", "Active"),
        ("PRECEDENTE", "Précédente"),
        ("ARCHIVEE", "Archivée"),
        ("PREVISIONNELLE", "Prévisionnelle"),
    ]
    libelle = models.CharField(max_length=20, unique=True)
    statut = models.CharField(max_length=20, choices=STATUTS, default="ACTIVE")

    class Meta:
        verbose_name = "Ane akademik"

    def __str__(self):
        return self.libelle


class Classe(models.Model):
    CYCLES = [("PRES", "Préscolaire"), ("FOND", "Fondamental"), ("SEC", "Secondaire")]
    nom = models.CharField(max_length=100)
    cycle = models.CharField(max_length=5, choices=CYCLES, default="SEC")
    niveau = models.CharField(max_length=50, blank=True)
    annee = models.ForeignKey(AnneeAcademique, on_delete=models.PROTECT, related_name="classes")

    def __str__(self):
        return self.nom + " (" + self.annee.libelle + ")"


class Carnet(models.Model):
    """Kouvèti + idantite carnet yon elèv pou yon ane."""
    ecole = models.ForeignKey(Ecole, on_delete=models.CASCADE, related_name="carnets")
    eleve = models.ForeignKey("eleves.Eleve", on_delete=models.CASCADE, related_name="carnets")
    classe = models.ForeignKey(Classe, on_delete=models.PROTECT, null=True, blank=True)
    annee = models.ForeignKey(AnneeAcademique, on_delete=models.PROTECT, null=True, blank=True)

    titre_couverture = models.CharField(max_length=200, default="Bulletin Scolaire")
    sous_titre = models.CharField(max_length=200, default="3e cycle fond. et secondaire")
    phrase_couverture = models.CharField(max_length=250, blank=True,
        default="La Bergérie c'est l'excellence plus que la qualité !")
    devise_impression = models.CharField(max_length=250, blank=True,
        default="Au CELAB la moyenne de passage est 5.50.")
    photo_couverture = models.ImageField(upload_to="carnets/photos/", blank=True, null=True)

    qr_code = models.ImageField(upload_to="carnets/qr/", blank=True, null=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL)
    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("eleve", "annee")

    def generer_qr(self):
        url = "https://mondomaine.ht" + reverse("carnet:verifier", args=[self.pk])
        img = make_qr(url)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        self.qr_code.save("qr_carnet_" + str(self.pk) + ".png", ContentFile(buf.getvalue()), save=True)

    def __str__(self):
        return "Carnet " + str(self.eleve)


class PageCarnet(models.Model):
    """Chak paj andedan carnet la: règlement, idantite, bulletin, pòtrè..."""
    TYPES = [
        ("REGLEMENT", "Règlement intérieur"),
        ("IDENTITE", "Identité / Fiche"),
        ("BULLETIN", "Bulletin de notes"),
        ("PRESENCE", "Registre de présence"),
        ("OBSERVATION", "Observations / Correspondance"),
        ("LIBRE", "Paj lib"),
    ]
    carnet = models.ForeignKey(Carnet, on_delete=models.CASCADE, related_name="pages")
    type_page = models.CharField(max_length=15, choices=TYPES, default="LIBRE")
    numero = models.PositiveIntegerField()
    titre = models.CharField(max_length=200, blank=True)
    contenu = models.TextField(blank=True)
    modifiable = models.BooleanField(default=True)

    class Meta:
        ordering = ["numero"]
        unique_together = ("carnet", "numero")

    def __str__(self):
        return str(self.carnet) + " — p." + str(self.numero)
