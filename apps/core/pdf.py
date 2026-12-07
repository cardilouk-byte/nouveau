"""Génération des documents PDF : bulletin, certificat, reçu, rapport statistique."""
import io
from xml.sax.saxutils import escape

import qrcode
from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import School

_styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=_styles["Title"], fontSize=16, spaceAfter=4)
H2 = ParagraphStyle("H2", parent=_styles["Heading2"], fontSize=12)
BODY = ParagraphStyle("B", parent=_styles["BodyText"], fontSize=10, leading=14)
SMALL = ParagraphStyle("S", parent=_styles["BodyText"], fontSize=8, textColor=colors.grey)


def P(text, style=BODY):
    return Paragraph(escape(str(text)), style)


def verify_url(doc):
    return f"{settings.PUBLIC_BASE_URL}/verify/{doc.token}/"


def qr_image(url, size=3 * cm):
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return Image(buf, width=size, height=size)


def _header(school):
    parts = [P(school.name, H1)]
    if school.motto:
        parts.append(P(school.motto, SMALL))
    line = " · ".join(x for x in (school.address, school.commune, school.phone, school.email) if x)
    if line:
        parts.append(P(line, SMALL))
    parts.append(Spacer(1, 0.4 * cm))
    return parts


def _build(story):
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm).build(story)
    return buf.getvalue()


def _table(data, widths=None, header=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey), ("FONTSIZE", (0, 0), (-1, -1), 9),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    t.setStyle(TableStyle(style))
    return t


def _fmt(v):
    return "—" if v is None else f"{v:g}" if isinstance(v, (int, float)) else str(v)


def bulletin_pdf(data, student, doc):
    school = School.get()
    story = _header(school)
    title = f"BULLETIN SCOLAIRE – {data['period'] or 'Année complète'}"
    story += [P(title, H2), P(f"Année académique : {data['year']}")]
    story += [P(f"Élève : {student.full_name}   |   Matricule : {student.matricule}   |   Classe : {data['classroom']}"), Spacer(1, 0.3 * cm)]
    rows = [["Matière", "Professeur", "Coef.", "Moyenne /100", "Moy. classe"]]
    for s in data["subjects"]:
        rows.append([s["subject"], s["teacher"], _fmt(s["coefficient"]), _fmt(s["average"]), _fmt(s["class_average"])])
    story.append(_table(rows, [5 * cm, 4.5 * cm, 1.5 * cm, 3 * cm, 3 * cm]))
    story.append(Spacer(1, 0.4 * cm))
    summary = [
        ["Moyenne générale", f"{_fmt(data['general_average'])} /100"],
        ["Rang", f"{_fmt(data['rank'])} / {data['ranked_students']}"],
        ["Appréciation", data["appreciation"]],
        ["Décision", data["decision"] or "—"],
        ["Absences / Retards", f"{data['absences']} / {data['lates']}"],
    ]
    story.append(_table(summary, [6 * cm, 6 * cm], header=False))
    story += [Spacer(1, 0.6 * cm), qr_image(verify_url(doc)),
              P("Scannez le QR code pour vérifier l'authenticité de ce document.", SMALL),
              P(f"Document n° {doc.token}", SMALL)]
    return _build(story)


def certificate_pdf(student, enrollment, doc):
    school = School.get()
    story = _header(school)
    story += [Spacer(1, 1 * cm), P("CERTIFICAT DE SCOLARITÉ", H1), Spacer(1, 0.8 * cm)]
    text = (
        f"Nous soussignés, direction de {school.name}, certifions que l'élève {student.full_name}, "
        f"matricule {student.matricule}, né(e) le {student.birth_date or '—'} à {student.birth_place or '—'}, "
        f"est régulièrement inscrit(e) en {enrollment.classroom.name} pour l'année académique {enrollment.year.name}."
    )
    story += [P(text), Spacer(1, 0.6 * cm), P("En foi de quoi, le présent certificat lui est délivré pour servir et valoir ce que de droit."),
              Spacer(1, 1.2 * cm), qr_image(verify_url(doc)), P(f"Document n° {doc.token}", SMALL)]
    return _build(story)


def receipt_pdf(payment):
    from apps.students.models import IssuedDocument

    school = School.get()
    fee = payment.student_fee
    doc, _ = IssuedDocument.objects.get_or_create(
        kind="receipt", student=fee.student, label=payment.receipt_number,
        defaults={"payload": {"amount": str(payment.amount), "date": str(payment.paid_at), "fee": fee.fee_type.name}},
    )
    story = _header(school)
    story += [P(f"REÇU DE PAIEMENT N° {payment.receipt_number}", H2)]
    rows = [
        ["Élève", f"{fee.student.full_name} ({fee.student.matricule})"],
        ["Frais", fee.fee_type.name],
        ["Montant payé", f"{payment.amount} HTG"],
        ["Mode", payment.get_method_display()],
        ["Date", str(payment.paid_at)],
        ["Référence", payment.reference or "—"],
        ["Solde restant", f"{fee.balance} HTG"],
    ]
    story += [_table(rows, [4 * cm, 10 * cm], header=False), Spacer(1, 0.5 * cm), qr_image(verify_url(doc), 2.5 * cm)]
    return _build(story)


def stats_report_pdf(stats):
    school = School.get()
    story = _header(school) + [P("RAPPORT STATISTIQUE", H2)]
    if not stats.get("year"):
        story.append(P(stats.get("message", "Aucune donnée.")))
        return _build(story)
    story.append(P(f"Année académique : {stats['year']['name']}"))
    k = stats["kpis"]
    story.append(_table([["Élèves inscrits", "Enseignants", "Taux de réussite", "Moyenne", "Ponctualité"],
                         [k["students"], k["teachers"], _fmt(k["success_rate"]), _fmt(k["average"]), _fmt(k["punctuality"])]]))
    for key, title in (("performance_by_cycle", "Performance par cycle"), ("evolution_by_period", "Évolution par période"),
                       ("average_by_class", "Moyenne par classe")):
        rows = [[title, "Moyenne /100"]] + [[r["label"], r["average"]] for r in stats[key]]
        story += [Spacer(1, 0.4 * cm), _table(rows, [9 * cm, 4 * cm])]
    if stats.get("finance"):
        f = stats["finance"]
        rows = [["Finances (HTG)", ""], ["Recettes", f["income_total"]], ["Dépenses", f["expenses_total"]],
                ["Solde", f["balance"]], ["Dettes en cours", f.get("outstanding_debts", 0)]]
        story += [Spacer(1, 0.4 * cm), _table(rows, [9 * cm, 4 * cm])]
    return _build(story)
