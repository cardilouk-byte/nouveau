from .models import Notification


def notifie(user, titre, message="", type_notif="GENERAL", url=""):
    if user is None:
        return None
    return Notification.objects.create(
        destinataire=user, titre=titre, message=message,
        type_notif=type_notif, url=url,
    )


def notifie_paiement(paiement):
    """Lè yon peman antre: notifikasyon pou paran an (itilizatè ki konekte ak elèv la)."""
    eleve = paiement.eleve
    parent_user = getattr(eleve, "parent_user", None)
    notifie(
        parent_user,
        "Peman resevwa — " + eleve.nom_complet,
        "Nou resevwa " + str(paiement.montant) + " G (" + paiement.motif +
        "). Resi: " + paiement.numero_recu + ".",
        "PAIEMENT",
        url="/finances/eleve/" + str(eleve.pk) + "/situation/",
    )
    # Notifikasyon pou comptable ki te anrejistre peman an
    notifie(paiement.enregistre_par,
            "Resi " + paiement.numero_recu + " kreye",
            "Peman pou " + eleve.nom_complet + " anrejistre.",
            "PAIEMENT")


def notifie_bulletin_pare(carnet):
    """Bulletin la pare. Si elèv la a jou, paran an resevwa l; sinon nou eksplike kisa pou fè."""
    eleve = carnet.eleve
    parent_user = getattr(eleve, "parent_user", None)
    from finances.services import situation
    _, _, _, a_jour = situation(eleve)
    url = "/carnet/" + str(carnet.pk) + "/"
    if a_jour:
        notifie(parent_user, "Bulletin pare — " + eleve.nom_complet,
                "Bulletin " + str(carnet.annee) + " la pare. Ou ka wè l epi telechaje PDF la.",
                "BULLETIN", url)
    else:
        notifie(parent_user, "Bulletin rete bloke — " + eleve.nom_complet,
                "Pou resevwa bulletin " + str(carnet.annee) +
                " la, tanpri regle rès frais lekòl la nan biwo comptability a.",
                "BULLETIN", url="/finances/eleve/" + str(eleve.pk) + "/situation/")


def notifie_bulletin_bloke(user, eleve):
    notifie(user, "Aksè bulletin refize — " + eleve.nom_complet,
            "Frais lekòl la poko konplè. Règ: bulletin la lè peman an fini.",
            "BULLETIN")
