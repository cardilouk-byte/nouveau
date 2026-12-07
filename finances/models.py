from django.conf import settings
from django.db import models


class FraisAnnee(models.Model):
    """Frais total pou yon elèv nan yon ane (inscriptions, scolarité...)."""
    eleve = models.ForeignKey("eleves.Eleve", on_delete=models.CASCADE, related_name="frais")
    annee = models.ForeignKey("carnet.AnneeAcademique", on_delete=models.PROTECT)
    montant_total = models.DecimalField(max_digits=10, decimal_places=2)
    motif = models.CharField(max_length=200, default="Frais scolarité annuels")

    class Meta:
        unique_together = ("eleve", "annee")

    def __str__(self):
        return str(self.eleve) + " — " + str(self.montant_total)


class Paiement(models.Model):
    eleve = models.ForeignKey("eleves.Eleve", on_delete=models.CASCADE, related_name="paiements")
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    motif = models.CharField(max_length=200, default="Versement")
    numero_recu = models.CharField(max_length=40, unique=True)
    date = models.DateTimeField(auto_now_add=True)
    enregistre_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-date"]

    def save(self, *args, **kwargs):
        created = self.pk is None
        super().save(*args, **kwargs)
        if created:
            # Notifye paran an + sekretarya otomatikman
            from notifications.services import notifie_paiement
            notifie_paiement(self)

    def __str__(self):
        return self.numero_recu + " — " + str(self.montant)
