# SMART SCHOOL ARCHIVE

Platfòm jesyon, achiv ak analiz lekòl ann Ayiti (Django), ak **site vitrine + Website Builder entegre**.

## Enstalasyon

    pip install -r requirements.txt
    python manage.py makemigrations
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py seed_demo        # done demo (lekòl, klas, elèv, nòt, peman)
    python manage.py runserver

- Site piblik: http://localhost:8000/
- Konnexion: http://localhost:8000/login/ (kont demo: `admin` / `demo1234`)
- Tablo bò lekòl: http://localhost:8000/tableau/
- API REST: http://localhost:8000/api/ · Admin: http://localhost:8000/admin/
- Panel sit vitrine: http://localhost:8000/panel/website/ (mande kont staff)

## Règ fondamantal pwojè a
1. **Yon onglet = yon paj endividyèl** ak pwòp URL l.
2. Tout konfigirasyon **santralize** nan Panneau de configuration (/panel/configuration/).
3. Tout pataje menm design system lan; tout chanjman gen **audit**.

## Modil

### Website (site vitrine + builder)
- **20 modèl design** (achitekti vizyèl diferan chak youn): /panel/website/templates/
- **Gestion des pages**: kreye, SEO, statut (Brouillon / Préprod / Publiée), preview: /panel/website/pages/
- **Éditeur visuel (Builder)**: /panel/website/builder/<id>/
  - Chak seksyon: Modifier, Dupliquer, Supprimer, Masquer, Monter/Desendre
  - 11 composants: Hero, Texte, Cartes, Stats, Slider, Témoignages, CTA, FAQ, Contact, Galerie, HTML
  - **Motion Studio**: fade-in / slide-in / zoom-in + durée/délai
- **Header** (/panel/website/header/) ak **Footer** (/panel/website/footer/): logo, meni, sticky, glass, annonce
- **Design System Manager** (/panel/website/design/): koulè, tipografi, arondi, ombres — aplike sou tout paj
- **Médiathèque** (/panel/website/media/), **SEO** (/panel/website/seo/)
- **Version History**: chak modifikasyon sove yon vèsyon, rollback an 1 klik

### Sistèm jesyon lekòl konplè (apps/ — SmartSchool)
Tout modil lekòl la nan yon sèl bazdone, ak API REST (`/api/`), audit otomatik ak 7 wòl:

| App | Kontni |
|---|---|
| `apps.accounts` | Itilizatè + wòl (admin, pwofesè, sekretè, kontab, paran, elèv, enspektè) |
| `apps.core` | Idantite lekòl, ane akademik (klotur/pasaj), peryòd, jounal audit, estatistik, ekspò Excel/PDF |
| `apps.academics` | Nivo, klas, matyè, pwofesè–matyè–koefisyan |
| `apps.students` | Dosye elèv (matrikil oto), paran, enskripsyon, dokiman, bulletin PDF + QR (`/verify/<token>/`) |
| `apps.grading` | Evalyasyon, nòt, mwayèn pondere, klasman, quiz |
| `apps.attendance` | Apèl klas, reta, jistifikasyon, disiplin |
| `apps.finance` | Kalite frè, frè pa elèv, peman, resi PDF, depans, bidjè, bilan |
| `apps.ai` | Asistan lekti sèlman (elèv an risk, absans, bilan finansye) |

Ansyen modil yo (`eleves`, `carnet`, `finances`) rete pou sit vitrine ak kanè eskòl la.

### Gestyon lekòl (ansyen modil)
- Elèv (dossye, rechèch), Carnet scolaire 3D + PDF + QR, Finans (**bulletin bloke jiskaske peman fini**), Notifications

### Sistèm
- **Design Backup** (JSON konplè + restore) ak **System Backup** (dump done + telechajman)
- **Audit**: jounal pwoteje, itilizatè pa ka efasé tras yo
- **Panneau de configuration**: 15 kategori paramèt nan bazdone

## Pwochen faz
Peryòd/nòt/bulletin, presans, salarite, IA assistant, multi-écoles, abonnements + CRM, GrapesJS couche.
