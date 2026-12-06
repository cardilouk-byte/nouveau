from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.template.loader import render_to_string
from .forms import CarnetCouvertureForm, PageCarnetForm
from .models import Carnet
from finances.services import bulletin_debloke
from notifications.services import notifie_bulletin_bloke


@login_required
def carnet_detail(request, pk):
    carnet = get_object_or_404(Carnet, pk=pk)
    debloke = bulletin_debloke(carnet.eleve, request.user)
    return render(request, "carnet/carnet.html", {"carnet": carnet, "debloke": debloke})


@permission_required("carnet.change_carnet", raise_exception=True)
def modifier_couverture(request, pk):
    carnet = get_object_or_404(Carnet, pk=pk)
    if request.method == "POST":
        form = CarnetCouvertureForm(request.POST, request.FILES, instance=carnet)
        if form.is_valid():
            form.save()
            return redirect("carnet:detail", pk=pk)
    else:
        form = CarnetCouvertureForm(instance=carnet)
    return render(request, "carnet/form_couverture.html", {"form": form, "carnet": carnet})


@permission_required("carnet.add_pagecarnet", raise_exception=True)
def ajouter_page(request, carnet_pk):
    carnet = get_object_or_404(Carnet, pk=carnet_pk)
    if request.method == "POST":
        form = PageCarnetForm(request.POST)
        if form.is_valid():
            page = form.save(commit=False)
            page.carnet = carnet
            page.save()
            return redirect("carnet:detail", pk=carnet_pk)
    else:
        form = PageCarnetForm(initial={"numero": carnet.pages.count() + 1})
    return render(request, "carnet/form_page.html", {"form": form, "carnet": carnet})


@permission_required("carnet.delete_pagecarnet", raise_exception=True)
def supprimer_page(request, pk):
    page = get_object_or_404(PageCarnet, pk=pk)
    carnet_pk = page.carnet_id
    page.delete()
    return redirect("carnet:detail", pk=carnet_pk)


@login_required
def carnet_pdf(request, pk):
    """PDF carnet la — BLOKE si elèv la poko a jou ak peman l (eksepte pèsonèl lekòl la)."""
    carnet = get_object_or_404(Carnet, pk=pk)
    if not bulletin_debloke(carnet.eleve, request.user):
        notifie_bulletin_bloke(request.user, carnet.eleve)
        return render(request, "carnet/bloke.html", {"carnet": carnet}, status=403)
    html = render_to_string("carnet/carnet_print.html", {"carnet": carnet}, request=request)
    try:
        from weasyprint import HTML
        pdf = HTML(string=html).write_pdf()
    except Exception:
        pdf = html.encode("utf-8")
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = "filename=carnet_" + carnet.eleve.matricule + ".pdf"
    return resp


def verifier_carnet(request, pk):
    """Paj QR code a mennen — verifye otantisite dokiman an."""
    carnet = get_object_or_404(Carnet, pk=pk)
    return render(request, "carnet/verifier.html", {"carnet": carnet})
