from django.db import models


class Eleve(models.Model):
    SEXE = [("M", "Masculin"), ("F", "Feminin")]
    matricule = models.CharField(max_length=30, unique=True)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    sexe = models.CharField(max_length=1, choices=SEXE, blank=True)
    date_naissance = models.DateField(null=True, blank=True)
    lieu_naissance = models.CharField(max_length=100, blank=True)
    adresse = models.CharField(max_length=250, blank=True)
    parent_contact = models.CharField(max_length=100, blank=True)
    photo = models.ImageField(upload_to="eleves/photos/", blank=True, null=True)

    class Meta:
        ordering = ["nom", "prenom"]

    def __str__(self):
        return self.nom + " " + self.prenom + " (" + self.matricule + ")"

    @property
    def nom_complet(self):
        return self.prenom + " " + self.nom
