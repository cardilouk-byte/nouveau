from django.conf import settings
from django.db import models


class JournalAudit(models.Model):
    """Traçabilité: itilizatè pa ka efasé tras yo."""
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL)
    action = models.CharField(max_length=60)
    objet = models.CharField(max_length=200, blank=True)
    detail = models.TextField(blank=True)
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
        verbose_name = "Ligne audit"

    def __str__(self):
        return self.action + " — " + self.objet
