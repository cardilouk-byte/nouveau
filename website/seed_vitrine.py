"""Kontni demo pou site vitrine a.

Sèvi sèlman lè bazdone a pa gen okenn paj: konsa yon enstalasyon fre afiche
yon sit konplè (hero, diaporama, seksyon, header, footer) olye de yon paj blanch.
"""

from .models import (DesignSystem, FooterConfig, HeaderConfig, SitePage,
                     SiteSection)

PHOTO = "https://images.unsplash.com/photo-{id}?auto=format&fit=crop&w={w}&q=80"


def _img(photo_id, w=1800):
    return PHOTO.format(id=photo_id, w=w)


def _sections():
    """Lis seksyon yo: (tip, titre, config)."""
    return [
        ("SLIDER", "La plateforme scolaire", {
            "hauteur": "92vh",
            "delai": 6500,
            "slides": [
                {"eyebrow": "Plateforme scolaire",
                 "titre": "La mémoire de votre école, enfin organisée.",
                 "texte": "Élèves, carnets scolaires, finances et communication réunis dans un seul système clair et sécurisé.",
                 "bouton_label": "Découvrir la plateforme", "bouton_url": "#fonctionnalites",
                 "image": _img("1521587760476-6c12a4b040da")},
                {"eyebrow": "Carnet scolaire",
                 "titre": "Un carnet qui traverse les années.",
                 "texte": "Notes, présences et bulletins conservés, consultables et vérifiables à tout moment.",
                 "bouton_label": "Voir les modules", "bouton_url": "#modules",
                 "image": _img("1562774053-701939374585")},
                {"eyebrow": "Finances",
                 "titre": "Chaque gourde, tracée.",
                 "texte": "Frais, paiements et situations financières transparents pour l'école comme pour les familles.",
                 "bouton_label": "Parler à l'équipe", "bouton_url": "#contact",
                 "image": _img("1497633762265-9d179a990aa6")},
            ],
        }),
        ("CARTES", "Tout votre établissement, un seul système", {
            "eyebrow": "Fonctionnalités",
            "sous_titre": "Six modules qui partagent la même base : une seule saisie, partout, tout de suite.",
            "items": [
                {"icone": "🎓", "titre": "Dossiers élèves",
                 "texte": "Identité, parcours, contacts et documents réunis dans un dossier unique, consultable en un clic."},
                {"icone": "📘", "titre": "Carnet scolaire",
                 "texte": "Notes, appréciations et bulletins générés, vérifiables par QR code et conservés année après année."},
                {"icone": "💳", "titre": "Finances",
                 "texte": "Frais, paiements et situations par famille. Un bulletin ne se débloque que lorsque le compte est à jour."},
                {"icone": "🗓️", "titre": "Présences & planning",
                 "texte": "Appel quotidien, emplois du temps et alertes automatiques aux parents."},
                {"icone": "🔔", "titre": "Notifications",
                 "texte": "Chaque événement important arrive au bon destinataire, au bon moment."},
                {"icone": "🗂️", "titre": "Archives & audit",
                 "texte": "Chaque modification est tracée. Rien ne s'efface, tout se retrouve."},
            ],
        }),
        ("STATS", "", {
            "items": [
                {"chiffre": "1250", "label": "Élèves suivis"},
                {"chiffre": "42", "label": "Classes actives"},
                {"chiffre": "98", "suffix": " %", "label": "Présence moyenne"},
                {"chiffre": "12", "label": "Années d'archives"},
            ],
        }),
        ("TEXTE", "Né pour les écoles haïtiennes", {
            "eyebrow": "Notre approche",
            "texte": "Smart School Archive est né d'un constat simple : les écoles haïtiennes gèrent une quantité "
                     "considérable d'informations précieuses — et les perdent souvent au fil des années.\n\n"
                     "Nous avons construit une plateforme qui traite l'administration comme une archive vivante : "
                     "chaque élève, chaque note, chaque paiement trouve sa place et reste retrouvable.\n\n"
                     "Pas de tableur égaré, pas de registre illisible. Une seule source de vérité, accessible aux "
                     "personnes qui en ont besoin, au moment où elles en ont besoin.",
        }),
        ("TEMOIGNAGES", "Ils nous font confiance", {
            "eyebrow": "Témoignages",
            "sous_titre": "Des directions, des enseignants et des familles qui ont retrouvé leur temps.",
            "items": [
                {"texte": "Avant, la fin d'année était un cauchemar de registres. Aujourd'hui, les bulletins "
                          "sortent en une après-midi.",
                 "auteur": "Marie-Lourdes Joseph", "ecole": "Collège Saint-Jean"},
                {"texte": "Les parents voient la situation financière en temps réel. Les appels à la direction "
                          "ont diminué de moitié.",
                 "auteur": "Jean-Robert Pierre", "ecole": "École Mixte de Delmas"},
                {"texte": "Chaque note est tracée. Si une erreur se glisse, on la retrouve et on la corrige "
                          "sans tout reprendre.",
                 "auteur": "Nadège Augustin", "ecole": "Institution Sainte-Rose"},
            ],
        }),
        ("CTA", "", {
            "titre": "Prêt à moderniser votre école ?",
            "sous_titre": "Une démonstration de vingt minutes suffit pour voir la différence.",
            "bouton_label": "Demander une démonstration",
            "bouton_url": "#contact",
        }),
        ("FAQ", "Questions fréquentes", {
            "eyebrow": "FAQ",
            "sous_titre": "Tout ce qu'une direction demande avant de se lancer.",
            "items": [
                {"question": "Faut-il être informaticien pour utiliser la plateforme ?",
                 "reponse": "Non. L'interface est pensée pour une secrétaire, un comptable ou un directeur, "
                            "sans formation technique. Une heure de prise en main suffit."},
                {"question": "Nos données sont-elles conservées d'une année à l'autre ?",
                 "reponse": "Oui. Les dossiers, notes et paiements restent archivés et consultables, même après "
                            "le départ d'une promotion."},
                {"question": "Peut-on bloquer un bulletin si les frais ne sont pas payés ?",
                 "reponse": "Oui, c'est un réglage de l'établissement. Le bulletin reste bloqué jusqu'à ce que "
                            "la situation financière soit régularisée."},
                {"question": "Combien de temps pour démarrer ?",
                 "reponse": "Une école type est opérationnelle en quelques jours : import des élèves, création "
                            "des classes, puis première période de notes."},
            ],
        }),
        ("CONTACT", "Parlons de votre établissement", {
            "sous_titre": "Dites-nous où vous en êtes, nous revenons vers vous rapidement.",
        }),
    ]


def assurer_site_par_defaut():
    """Kreye paj akèy demo a + header/footer/design si bazdone a vid."""
    if SitePage.objects.exists():
        return None

    design = DesignSystem.charger()
    design.config = {
        "couleur_primaire": "#0F172A", "couleur_secondaire": "#2563EB",
        "couleur_fond": "#FCFCFD", "couleur_texte": "#0F172A",
        "police_titres": "'Inter','Segoe UI',system-ui,sans-serif",
        "police_texte": "'Inter','Segoe UI',system-ui,sans-serif",
        "taille_base": "18px", "arrondi": "18px",
        "ombre": "0 20px 50px -30px rgba(15,23,42,.45)",
        "espacement": "24px", "largeur_max": "1400px", "mode_sombre": False,
    }
    design.save()

    header = HeaderConfig.charger()
    header.nom_site = "Smart School Archive"
    header.sous_titre = "L'avenir de la gestion scolaire commence ici."
    header.barre_annonce = "Rentrée 2026 — les inscriptions sont ouvertes"
    header.menu = [
        {"label": "Fonctionnalités", "url": "#fonctionnalites"},
        {"label": "Modules", "url": "#modules"},
        {"label": "Témoignages", "url": "#temoignages"},
        {"label": "FAQ", "url": "#faq"},
        {"label": "Contact", "url": "#contact"},
    ]
    header.save()

    footer = FooterConfig.charger()
    footer.colonnes = [
        {"titre": "Plateforme", "liens": [
            {"label": "Fonctionnalités", "url": "#fonctionnalites"},
            {"label": "Modules", "url": "#modules"},
            {"label": "Demander une démo", "url": "#contact"},
        ]},
        {"titre": "Établissement", "liens": [
            {"label": "Élèves", "url": "/eleves/"},
            {"label": "Carnet scolaire", "url": "/carnet/"},
            {"label": "Finances", "url": "/finances/"},
        ]},
        {"titre": "Ressources", "liens": [
            {"label": "FAQ", "url": "#faq"},
            {"label": "Contact", "url": "#contact"},
            {"label": "Connexion", "url": "/admin/login/"},
        ]},
    ]
    footer.save()

    page = SitePage.objects.create(
        titre="Accueil", slug="accueil", statut="PUBLIE", ordre=0, visible_menu=False,
        meta_titre="La mémoire de votre école, organisée",
        meta_description="Gestion des élèves, carnet scolaire, finances et communication : "
                         "une seule plateforme pour votre établissement.",
    )
    for ordre, (type_s, titre, config) in enumerate(_sections(), start=1):
        SiteSection.objects.create(page=page, type_section=type_s, titre=titre,
                                   config=config, ordre=ordre)
    return page
