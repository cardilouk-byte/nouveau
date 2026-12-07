"""Sèvis piblik: ranni paj vitrine nan ak design system lan."""


def style_vars(design):
    c = design.config or {}
    return {
        "primaire": c.get("couleur_primaire", "#0F172A"),
        "secondaire": c.get("couleur_secondaire", "#2563EB"),
        "fond": "#0f172a" if c.get("mode_sombre") else c.get("couleur_fond", "#FCFCFD"),
        "texte": "#e5e7eb" if c.get("mode_sombre") else c.get("couleur_texte", "#0F172A"),
        "police_titres": c.get("police_titres", "'Inter','Segoe UI',system-ui,sans-serif"),
        "police_texte": c.get("police_texte", "'Inter','Segoe UI',system-ui,sans-serif"),
        "taille": c.get("taille_base", "18px"),
        "arrondi": c.get("arrondi", "18px"),
        "ombre": c.get("ombre", "0 20px 50px -30px rgba(15,23,42,.45)"),
        "espace": c.get("espacement", "24px"),
        "largeur": c.get("largeur_max", "1400px"),
    }


def anim_style(section):
    """CSS inline pou Motion Studio (fade, slide, zoom...)."""
    a = section.animation or {}
    t = a.get("type", "")
    if not t:
        return ""
    duree = a.get("duree", 800)
    delai = a.get("delai", 0)
    transforms = {
        "fade-in": "opacity:0", "slide-in": "opacity:0;transform:translateY(24px)",
        "zoom-in": "opacity:0;transform:scale(.94)",
    }
    base = transforms.get(t, "")
    if not base:
        return ""
    return base + (";animation:ssa-anim " + str(duree) + "ms ease " + str(delai) + "ms forwards")
