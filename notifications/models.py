from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Yon notifikasyon pou yon itilizatè — manje tout apps la."""
    TYPES = [
        ("PAIEMENT", "Peman"),
        ("BULLETIN", "Bulletin"),
        ("ABSENCE", "Absans"),
        ("DISCIPLINE", "Diskiplin"),
        ("GENERAL", "Jeneral"),
    ]
    destinataire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                     related_name="notifications")
    type_notif = models.CharField(max_length=15, choices=TYPES, default="GENERAL")
    titre = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    url = models.CharField(max_length=300, blank=True)
    lu = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]

    def __str__(self):
        return self.titre + " → " + str(self.destinataire)
