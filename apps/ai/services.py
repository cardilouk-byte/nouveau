"""
Assistant d'analyse scolaire.

Principe de sécurité : l'IA ne MODIFIE jamais de données. Elle lit des résultats calculés par le
système (jamais inventés), puis les met en forme. Sans clé API, l'assistant répond avec un texte
généré localement à partir des mêmes données.
"""
import json
import re
import urllib.request
from datetime import date

from django.conf import settings
from django.db.models import Count, Q

from apps.core.models import AcademicYear
from apps.core.stats import compare_years, dashboard_stats

INTENTS = [
    ("risk", r"difficult|difikilt|risque|risk|faible|echec|échec|redoubl|struggl"),
    ("absence", r"absen|retard|ponctual|abse"),
    ("finance", r"financ|bilan|recette|d[ée]pense|dette|kòb|lajan|paiement|payment|budget"),
    ("teachers", r"publi|enseignant|professeur|pwofes[eè]|notes? (manquant|pas encore)|retard.*notes"),
    ("compare", r"compar|pr[ée]c[ée]dent|ann[ée]e derni|evolu|évolu"),
]


def detect_intent(question):
    q = question.lower()
    for name, pattern in INTENTS:
        if re.search(pattern, q):
            return name
    return "overview"


def gather(intent):
    from apps.grading.services import risk_students

    year = AcademicYear.current()
    if intent == "risk":
        return {"students_at_risk": risk_students(year, limit=15)}
    if intent == "absence":
        s = dashboard_stats({}, include_finance=False)
        return {"absence_by_class": s.get("absence_by_class"), "attendance": s.get("attendance_distribution"),
                "punctuality_pct": (s.get("kpis") or {}).get("punctuality")}
    if intent == "finance":
        today = date.today()
        s = dashboard_stats({}, include_finance=True)
        from apps.finance.views import finance_summary

        month = finance_summary(today.replace(day=1), today)
        return {"month_summary": month, "year_summary": s.get("finance")}
    if intent == "teachers":
        s = dashboard_stats({}, include_finance=False)
        rows = [t for t in s.get("teachers_activity", []) if t["pending"] > 0]
        return {"teachers_with_unpublished_evaluations": rows}
    if intent == "compare":
        ids = list(AcademicYear.objects.order_by("-start_date").values_list("pk", flat=True)[:2])
        return {"years": compare_years(ids)}
    s = dashboard_stats({}, include_finance=False)
    return {"overview": {"year": s.get("year"), "kpis": s.get("kpis")}}


def local_answer(intent, data):
    """Réponse de secours sans appel externe : lisible et fidèle aux données."""
    if intent == "risk":
        rows = data["students_at_risk"]
        if not rows:
            return "Aucun élève à risque détecté pour le moment."
        lines = [f"{r['name']} ({r['classroom']}) : {', '.join(r['reasons'])}" for r in rows[:10]]
        return f"{len(rows)} élève(s) à surveiller :\n- " + "\n- ".join(lines)
    if intent == "absence":
        rows = data.get("absence_by_class") or []
        if not rows:
            return "Aucune donnée de présence enregistrée."
        lines = [f"{r['label']} : {r['absences']} absence(s) sur {r['records']} appels" for r in rows[:5]]
        return "Classes avec le plus d'absences :\n- " + "\n- ".join(lines)
    if intent == "finance":
        m, y = data["month_summary"], data.get("year_summary") or {}
        return (f"Ce mois : recettes {m['income_total']:.2f} HTG, dépenses {m['expenses_total']:.2f} HTG, "
                f"solde {m['balance']:.2f} HTG. Dettes en cours sur l'année : {y.get('outstanding_debts', 0):.2f} HTG.")
    if intent == "teachers":
        rows = data["teachers_with_unpublished_evaluations"]
        if not rows:
            return "Tous les enseignants ont publié leurs évaluations."
        return "Évaluations non publiées :\n- " + "\n- ".join(f"{r['teacher']} : {r['pending']}" for r in rows)
    if intent == "compare":
        return "Comparaison des années :\n- " + "\n- ".join(
            f"{r['year']} : moyenne {r['average']}%, réussite {r['success_rate']}%, absences {r['absence_rate']}%"
            for r in data["years"])
    k = (data.get("overview") or {}).get("kpis") or {}
    return f"Élèves inscrits : {k.get('students')}, enseignants : {k.get('teachers')}, taux de réussite : {k.get('success_rate')}%."


SYSTEM = (
    "Tu es l'assistant d'analyse d'un établissement scolaire en Haïti. Réponds uniquement à partir des "
    "données JSON fournies. N'invente aucun chiffre, nom ou résultat. Si une donnée manque, dis-le. "
    "Tu ne peux modifier aucune note ni aucune donnée. Réponds dans la langue de la question "
    "(français ou créole haïtien), de façon claire et concise."
)


def llm_answer(question, data):
    key = settings.ANTHROPIC_API_KEY
    if not key:
        return None
    body = json.dumps({
        "model": settings.AI_MODEL,
        "max_tokens": 700,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": f"Question : {question}\n\nDonnées :\n{json.dumps(data, default=str, ensure_ascii=False)}"}],
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages", data=body,
        headers={"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"},
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            payload = json.loads(resp.read())
        return "".join(b.get("text", "") for b in payload.get("content", []) if b.get("type") == "text") or None
    except Exception:
        return None


def ask(question):
    intent = detect_intent(question)
    data = gather(intent)
    answer = llm_answer(question, data)
    source = "llm"
    if answer is None:
        answer, source = local_answer(intent, data), "local"
    return {"intent": intent, "answer": answer, "source": source, "data": data}
