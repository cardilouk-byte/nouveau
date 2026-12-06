import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render

from audit.services import tracer
from .models import CategorieConfig, Parametre


@staff_member_required
def index(request):
    return render(request, "panel/configuration/index.html", {
        "categories": CategorieConfig.CATEGORIES, "page_active": "config",
    })


@staff_member_required
def kategori(request, slug):
    cats = dict(CategorieConfig.CATEGORIES)
    if slug not in cats:
        return redirect("configuration:index")
    if request.method == "POST":
        # Fòm la voye param_<cle> pou chak paramèt ki egziste
        for p in Parametre.objects.filter(categorie=slug):
            if p.sensible:
                continue  # paramèt sansib mande validasyon espesyal
            nouvo = request.POST.get("param_" + str(p.pk))
            if nouvo is not None and nouvo != p.valeur:
                ansyen = p.valeur
                p.valeur = nouvo
                p.modifie_par = request.user
                p.save()
                tracer(request.user, "MODIFIE_PARAMETRE", str(p), "ansyen: " + str(ansyen)[:80])
        # Nouvo paramèt
        cle = request.POST.get("cle", "").strip()
        if cle:
            Parametre.objects.get_or_create(
                categorie=slug, cle=cle,
                defaults={"valeur": request.POST.get("valeur", ""),
                          "description": request.POST.get("description", ""),
                          "modifie_par": request.user})
            tracer(request.user, "CREE_PARAMETRE", slug + "." + cle)
        messages.success(request, "Konfigirasyon " + cats[slug] + " sove (istorik nan audit la).")
        return redirect("configuration:kategori", slug=slug)
    params = Parametre.objects.filter(categorie=slug)
    return render(request, "panel/configuration/kategori.html", {
        "slug": slug, "titre": cats[slug], "params": params,
        "categories": CategorieConfig.CATEGORIES, "page_active": "config",
    })


@staff_member_required
def parametre_supprimer(request, pk):
    p = get_object_or_404(Parametre, pk=pk)
    slug = p.categorie
    tracer(request.user, "SUPPRIME_PARAMETRE", str(p))
    p.delete()
    return redirect("configuration:kategori", slug=slug)
