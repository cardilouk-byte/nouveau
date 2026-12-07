import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from audit.services import tracer
from .models import (DesignSystem, FooterConfig, HeaderConfig, MediaItem,
                     SitePage, SiteSection, TemplateSite, VersionPage)
from .seed_vitrine import assurer_site_par_defaut
from .services import style_vars


# ============ SITE PIBLIK ============
def page_publique(request, slug=None):
    """Ranni yon paj pibliye ak header/footer + design system."""
    if slug is None:
        page = SitePage.objects.filter(statut="PUBLIE", ordre=0).first() or \
               SitePage.objects.filter(statut="PUBLIE").first()
        if page is None:
            page = assurer_site_par_defaut()
    else:
        page = get_object_or_404(SitePage, slug=slug, statut="PUBLIE")
    pages_menu = SitePage.objects.filter(statut="PUBLIE", visible_menu=True)
    header = HeaderConfig.charger()
    footer = FooterConfig.charger()
    design = DesignSystem.charger()
    return render(request, "website/page.html", {
        "page": page, "pages_menu": pages_menu, "header": header,
        "footer": footer, "design": design, "vars_style": style_vars(design),
    })


# ============ PANEL: SITE VITRINE ============
@staff_member_required
def site_vitrine(request):
    TemplateSite.seed()
    pages = SitePage.objects.all()
    publiees = pages.filter(statut="PUBLIE").count()
    return render(request, "panel/website/home.html", {
        "pages": pages, "publiees": publiees,
        "templates": TemplateSite.objects.all(),
        "nb_sections": SiteSection.objects.count(),
        "page_active": "site",
    })


@staff_member_required
def templates_liste(request):
    TemplateSite.seed()
    page = SitePage.objects.first()
    if request.method == "POST":
        tpl = get_object_or_404(TemplateSite, pk=request.POST.get("template"))
        page = SitePage.objects.filter(pk=request.POST.get("page")).first()
        if page:
            page.template = tpl
            page.save()
            tracer(request.user, "APLIQUE_TEMPLATE", "SitePage " + page.slug, tpl.nom)
            messages.success(request, "Modèl " + tpl.nom + " aplike sou paj " + page.titre + ".")
        return redirect("website:templates")
    return render(request, "panel/website/templates.html", {
        "templates": TemplateSite.objects.all(), "pages": SitePage.objects.all(),
        "page_active": "templates",
    })


@staff_member_required
def pages_liste(request):
    if request.method == "POST":
        titre = request.POST.get("titre", "").strip()
        if titre:
            slug = slugify(titre)
            if SitePage.objects.filter(slug=slug).exists():
                slug = slug + "-" + str(SitePage.objects.count() + 1)
            p = SitePage.objects.create(titre=titre, slug=slug)
            VersionPage.capturer(p, request.user, "Kreyasyon paj")
            tracer(request.user, "CREE_PAGE", "SitePage " + slug)
            messages.success(request, "Paj " + titre + " kreye.")
            return redirect("website:builder", pk=p.pk)
    return render(request, "panel/website/pages.html", {
        "pages": SitePage.objects.all(), "page_active": "pages",
    })


@staff_member_required
def page_editer(request, pk):
    """SEO + meta paj a."""
    page = get_object_or_404(SitePage, pk=pk)
    if request.method == "POST":
        for f in ["titre", "meta_titre", "meta_description"]:
            setattr(page, f, request.POST.get(f, getattr(page, f)))
        page.ordre = int(request.POST.get("ordre", page.ordre) or 0)
        page.visible_menu = bool(request.POST.get("visible_menu"))
        page.statut = request.POST.get("statut", page.statut)
        page.save()
        tracer(request.user, "MODIFIE_PAGE", "SitePage " + page.slug, request.POST.get("statut", ""))
        messages.success(request, "Paj sove.")
        return redirect("website:pages")
    return render(request, "panel/website/page_editer.html", {"page": page, "page_active": "pages"})


@staff_member_required
def page_supprimer(request, pk):
    page = get_object_or_404(SitePage, pk=pk)
    if request.method == "POST":
        tracer(request.user, "SUPPRIME_PAGE", "SitePage " + page.slug)
        page.delete()
        messages.success(request, "Paj efase.")
    return redirect("website:pages")


# ============ PANEL: BUILDER VIZYÈL ============
@staff_member_required
def builder(request, pk):
    page = get_object_or_404(SitePage, pk=pk)
    sections = page.sections.all()
    return render(request, "panel/website/builder.html", {
        "page": page, "sections": sections, "types": SiteSection._meta.get_field("type_section").choices,
        "page_active": "builder",
    })


@staff_member_required
def section_ajouter(request, page_pk):
    page = get_object_or_404(SitePage, pk=page_pk)
    if request.method == "POST":
        type_s = request.POST.get("type_section", "TEXTE")
        defaults = {
            "HERO": {"titre": page.titre, "sous_titre": "Une gestion scolaire intelligente.",
                     "bouton1_label": "Découvrir", "bouton1_url": "#", "hauteur": "80vh"},
            "TEXTE": {"texte": "Ekri kontni ou la..."},
            "CARTES": {"items": [{"titre": "Gestion", "texte": "...", "icone": "📚"}]},
            "STATS": {"items": [{"chiffre": "1250", "label": "Élèves"}]},
            "SLIDER": {"hauteur": "80vh", "delai": 6000, "slides": [
                {"eyebrow": "Diaporama", "titre": "Votre premier diaporama",
                 "texte": "Modifiez ce texte dans le builder.", "bouton_label": "En savoir plus",
                 "bouton_url": "#"},
            ]},
            "CTA": {"titre": "Demander une démo", "bouton_label": "Contact", "bouton_url": "#"},
        }
        VersionPage.capturer(page, request.user, "Ajoute seksyon " + type_s)
        SiteSection.objects.create(page=page, type_section=type_s,
                                   titre=request.POST.get("titre", ""), config=defaults.get(type_s, {}))
        tracer(request.user, "AJOUTE_SECTION", "SitePage " + page.slug, type_s)
        messages.success(request, "Seksyon ajoute.")
    return redirect("website:builder", pk=page_pk)


@staff_member_required
def section_editer(request, pk):
    section = get_object_or_404(SiteSection, pk=pk)
    if request.method == "POST":
        section.titre = request.POST.get("titre", section.titre)
        section.visible = bool(request.POST.get("visible"))
        try:
            section.config = json.loads(request.POST.get("config") or "{}")
        except json.JSONDecodeError:
            messages.error(request, "JSON konfigirasyon an pa valid.")
            return redirect("website:builder", pk=section.page_id)
        anim_type = request.POST.get("anim_type", "")
        section.animation = {"type": anim_type, "duree": int(request.POST.get("anim_duree", 800) or 800),
                             "delai": int(request.POST.get("anim_delai", 0) or 0)}
        section.save()
        VersionPage.capturer(section.page, request.user, "Modifie seksyon")
        tracer(request.user, "MODIFIE_SECTION", "SiteSection #" + str(pk))
        messages.success(request, "Seksyon sove.")
    return redirect("website:builder", pk=section.page_id)


@staff_member_required
def section_dupliquer(request, pk):
    s = get_object_or_404(SiteSection, pk=pk)
    s.pk = None
    s.titre = (s.titre + " (copie)").strip()
    s.save()
    tracer(request.user, "DUPLIQUE_SECTION", "SiteSection")
    return redirect("website:builder", pk=s.page_id)


@staff_member_required
def section_supprimer(request, pk):
    s = get_object_or_404(SiteSection, pk=pk)
    page_pk = s.page_id
    VersionPage.capturer(s.page, request.user, "Siprime seksyon")
    s.delete()
    messages.success(request, "Seksyon supprime (vèsyon an sove — ou ka retounen).")
    return redirect("website:builder", pk=page_pk)


@staff_member_required
def section_bascule_visible(request, pk):
    s = get_object_or_404(SiteSection, pk=pk)
    s.visible = not s.visible
    s.save()
    return redirect("website:builder", pk=s.page_id)


@staff_member_required
def section_deplacer(request, pk, direction):
    s = get_object_or_404(SiteSection, pk=pk)
    if direction == "haut":
        cible = SiteSection.objects.filter(page=s.page, ordre__lt=s.ordre).order_by("-ordre").first()
    else:
        cible = SiteSection.objects.filter(page=s.page, ordre__gt=s.ordre).order_by("ordre").first()
    if cible:
        s.ordre, cible.ordre = cible.ordre, s.ordre
        s.save(); cible.save()
    return redirect("website:builder", pk=s.page_id)


@staff_member_required
def version_creer(request, page_pk):
    page = get_object_or_404(SitePage, pk=page_pk)
    if request.method == "POST":
        v = VersionPage.capturer(page, request.user, request.POST.get("note", ""))
        messages.success(request, "Vèsyon #" + str(v.pk) + " sove.")
    return redirect("website:builder", pk=page_pk)


@staff_member_required
def versions_liste(request, page_pk):
    page = get_object_or_404(SitePage, pk=page_pk)
    if request.method == "POST":
        v = get_object_or_404(VersionPage, pk=request.POST.get("version"))
        v.restaurer(request.user)
        messages.success(request, "Paj la retounen sou vèsyon #" + str(v.pk) + ".")
        return redirect("website:builder", pk=page_pk)
    return render(request, "panel/website/versions.html", {
        "page": page, "versions": page.versions.all(), "page_active": "versions",
    })


# ============ PANEL: HEADER / FOOTER ============
@staff_member_required
def header_editer(request):
    h = HeaderConfig.charger()
    if request.method == "POST":
        h.nom_site = request.POST.get("nom_site", h.nom_site)
        h.sous_titre = request.POST.get("sous_titre", h.sous_titre)
        h.barre_annonce = request.POST.get("barre_annonce", "")
        h.sticky = bool(request.POST.get("sticky"))
        h.transparent = bool(request.POST.get("transparent"))
        h.glass = bool(request.POST.get("glass"))
        h.bouton_connexion = bool(request.POST.get("bouton_connexion"))
        h.bouton_inscription = bool(request.POST.get("bouton_inscription"))
        try:
            h.menu = json.loads(request.POST.get("menu") or "[]")
            h.reseaux = json.loads(request.POST.get("reseaux") or "{}")
        except json.JSONDecodeError:
            messages.error(request, "JSON meni a pa valid.")
            return redirect("website:header")
        if request.FILES.get("logo"):
            h.logo = request.FILES["logo"]
        h.save()
        tracer(request.user, "MODIFIE_HEADER")
        messages.success(request, "Header sove.")
        return redirect("website:header")
    return render(request, "panel/website/header.html", {"h": h, "page_active": "header"})


@staff_member_required
def footer_editer(request):
    f = FooterConfig.charger()
    if request.method == "POST":
        f.description = request.POST.get("description", f.description)
        f.copyright = request.POST.get("copyright", f.copyright)
        f.newsletter = bool(request.POST.get("newsletter"))
        try:
            f.colonnes = json.loads(request.POST.get("colonnes") or "[]")
            f.reseaux = json.loads(request.POST.get("reseaux") or "{}")
        except json.JSONDecodeError:
            messages.error(request, "JSON footer a pa valid.")
            return redirect("website:footer")
        f.save()
        tracer(request.user, "MODIFIE_FOOTER")
        messages.success(request, "Footer sove.")
        return redirect("website:footer")
    return render(request, "panel/website/footer.html", {"f": f, "page_active": "footer"})


# ============ PANEL: SLIDER / SECTIONS / DESIGN / MEDIA ============
@staff_member_required
def sliders_liste(request):
    sections = SiteSection.objects.filter(type_section="SLIDER").select_related("page")
    return render(request, "panel/website/sliders.html", {
        "sections": sections, "page_active": "sliders",
    })


@staff_member_required
def sections_liste(request):
    sections = SiteSection.objects.all().select_related("page")
    q = request.GET.get("q", "")
    if q:
        sections = sections.filter(titre__icontains=q)
    return render(request, "panel/website/sections.html", {
        "sections": sections, "q": q, "page_active": "sections",
    })


@staff_member_required
def design_editer(request):
    d = DesignSystem.charger()
    if request.method == "POST":
        d.nom = request.POST.get("nom", d.nom)
        try:
            d.config = json.loads(request.POST.get("config") or "{}")
        except json.JSONDecodeError:
            messages.error(request, "JSON design la pa valid.")
            return redirect("website:design")
        d.actif = True
        d.save()
        tracer(request.user, "MODIFIE_DESIGN")
        messages.success(request, "Design System sove — li aplike sou tout paj yo.")
        return redirect("website:design")
    return render(request, "panel/website/design.html", {"d": d, "page_active": "design"})


@staff_member_required
def media_liste(request):
    if request.method == "POST" and request.FILES.get("fichier"):
        MediaItem.objects.create(titre=request.POST.get("titre") or "Media",
                                 fichier=request.FILES["fichier"],
                                 type=request.POST.get("type", "IMAGE"))
        messages.success(request, "Media ajoute nan mediatek la.")
        return redirect("website:media")
    return render(request, "panel/website/media.html", {
        "items": MediaItem.objects.order_by("-cree_le"), "page_active": "media",
    })


@staff_member_required
def seo_liste(request):
    pages = SitePage.objects.all()
    if request.method == "POST":
        p = get_object_or_404(SitePage, pk=request.POST.get("page"))
        p.meta_titre = request.POST.get("meta_titre", p.meta_titre)
        p.meta_description = request.POST.get("meta_description", p.meta_description)
        p.save()
        tracer(request.user, "MODIFIE_SEO", "SitePage " + p.slug)
        messages.success(request, "SEO paj " + p.titre + " sove.")
        return redirect("website:seo")
    return render(request, "panel/website/seo.html", {"pages": pages, "page_active": "seo"})


@staff_member_required
def site_preview(request, pk):
    """Preview paj la menm si li poko pibliye (Edition / Préproduction)."""
    page = get_object_or_404(SitePage, pk=pk)
    pages_menu = SitePage.objects.filter(statut="PUBLIE", visible_menu=True)
    header = HeaderConfig.charger(); footer = FooterConfig.charger(); design = DesignSystem.charger()
    return render(request, "website/page.html", {
        "page": page, "pages_menu": pages_menu, "header": header,
        "footer": footer, "design": design, "vars_style": style_vars(design), "preview": True,
    })
