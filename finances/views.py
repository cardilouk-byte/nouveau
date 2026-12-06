from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import redirect, render, get_object_or_404
from eleves.models import Eleve
from notifications.services import notifie_bulletin_bloke
from .models import Paiement
from .services import situation


@login_required
@permission_required("finances.add_paiement", raise_exception=True)
def nouveau_paiement(request, eleve_pk):
    eleve = get_object_or_404(Eleve, pk=eleve_pk)
    if request.method == "POST":
        montant = request.POST.get("montant")
        motif = request.POST.get("motif", "Versement")
        numero = request.POST.get("numero_recu") or ("REC-" + str(Paiement.objects.count() + 1).zfill(6))
        if montant:
            Paiement.objects.create(
                eleve=eleve, montant=montant, motif=motif,
                numero_recu=numero, enregistre_par=request.user,
            )
            messages.success(request, "Peman anrejistre. Paran an resevwa notifikasyon an.")
            return redirect("eleves:detail", pk=eleve_pk)
    du, paye, reste, a_jour = situation(eleve)
    return render(request, "finances/nouveau_paiement.html", {
        "eleve": eleve, "total_du": du, "total_paye": paye, "reste": reste,
    })


@login_required
def situation_financiere(request, eleve_pk):
    """Vizualizasyon pou paran / direksyon: sa reste peye."""
    eleve = get_object_or_404(Eleve, pk=eleve_pk)
    du, paye, reste, a_jour = situation(eleve)
    return render(request, "finances/situation.html", {
        "eleve": eleve, "total_du": du, "total_paye": paye,
        "reste": reste, "a_jour": a_jour,
        "paiements": eleve.paiements.all(),
    })
