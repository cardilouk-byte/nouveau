from decimal import Decimal

from .models import FraisAnnee, Paiement


def situation(eleve, annee=None):
    """Retounen (total_du, total_paye, reste, a_jour) pou yon elèv."""
    frais = FraisAnnee.objects.filter(eleve=eleve)
    if annee is not None:
        frais = frais.filter(annee=annee)
    total_du = sum((f.montant_total for f in frais), Decimal("0"))
    total_paye = sum((p.montant for p in eleve.paiements.all()), Decimal("0"))
    reste = total_du - total_paye
    if total_du <= 0:
        # Pa gen frais anrejistre: konsidere kòm a jou (administrasyon an kontwole)
        return total_du, total_paye, reste, True
    return total_du, total_paye, reste, total_paye >= total_du


def bulletin_debloke(eleve, user):
    """Règ demokratik la: sèlman pèsonèl lekòl la oswa yon elèv ki a jou ka wè bulletin an."""
    if user.is_staff or user.is_superuser:
        return True
    if user.groups.filter(name__in=["Direction", "Secretaire", "Comptable", "Professeur"]).exists():
        return True
    _, _, _, a_jour = situation(eleve)
    return a_jour
