"""Statistiques du tableau de bord et comparaisons entre années."""
from decimal import Decimal

from django.db.models import Avg, Count, F, Q, Sum

from .models import AcademicYear, School

CYCLE_LABELS = {"preschool": "Préscolaire", "fundamental": "Fondamental", "secondary": "Secondaire"}


def _pick_year(year_id=None):
    if year_id:
        return AcademicYear.objects.filter(pk=year_id).first()
    return AcademicYear.current() or AcademicYear.objects.first()


def _grades(year, params):
    from apps.grading.models import Grade

    qs = Grade.objects.filter(evaluation__published=True, evaluation__class_subject__classroom__year=year)
    if params.get("period"):
        qs = qs.filter(evaluation__period_id=params["period"])
    if params.get("cycle"):
        qs = qs.filter(evaluation__class_subject__classroom__level__cycle=params["cycle"])
    if params.get("classroom"):
        qs = qs.filter(evaluation__class_subject__classroom_id=params["classroom"])
    if params.get("subject"):
        qs = qs.filter(evaluation__class_subject__subject_id=params["subject"])
    if params.get("sex"):
        qs = qs.filter(student__sex=params["sex"])
    if params.get("teacher"):
        qs = qs.filter(evaluation__class_subject__teacher_id=params["teacher"])
    return qs


def dashboard_stats(params, include_finance=False):
    from apps.accounts.models import User
    from apps.attendance.models import Attendance
    from apps.grading.models import Evaluation
    from apps.students.models import Enrollment

    year = _pick_year(params.get("year"))
    if year is None:
        return {"year": None, "message": "Aucune année académique configurée."}
    passing = float(School.get().passing_grade)
    grades = _grades(year, params)

    totals = grades.aggregate(
        avg=Avg("percent"), n=Count("id"), ok=Count("id", filter=Q(percent__gte=passing))
    )
    success_rate = round(100 * totals["ok"] / totals["n"], 1) if totals["n"] else None

    cycle_rows = grades.values("evaluation__class_subject__classroom__level__cycle").annotate(avg=Avg("percent"))
    by_cycle = [
        {"label": CYCLE_LABELS.get(r["evaluation__class_subject__classroom__level__cycle"], "?"),
         "average": round(float(r["avg"]), 1)}
        for r in cycle_rows
    ]
    period_rows = (
        grades.values("evaluation__period__order", "evaluation__period__name")
        .annotate(avg=Avg("percent")).order_by("evaluation__period__order")
    )
    evolution = [{"label": r["evaluation__period__name"], "average": round(float(r["avg"]), 1)} for r in period_rows]
    class_rows = (
        grades.values("evaluation__class_subject__classroom__name").annotate(avg=Avg("percent")).order_by("-avg")
    )
    by_class = [{"label": r["evaluation__class_subject__classroom__name"], "average": round(float(r["avg"]), 1)} for r in class_rows]

    att = Attendance.objects.filter(date__range=(year.start_date, year.end_date))
    att_counts = att.aggregate(
        present=Count("id", filter=Q(status="present")),
        absent=Count("id", filter=Q(status="absent")),
        late=Count("id", filter=Q(status="late")),
    )
    attended = att_counts["present"] + att_counts["late"]
    punctuality = round(100 * att_counts["present"] / attended, 1) if attended else None
    absence_by_class = [
        {"label": r["classroom__name"], "absences": r["a"], "records": r["t"]}
        for r in att.values("classroom__name")
        .annotate(a=Count("id", filter=Q(status="absent")), t=Count("id")).order_by("-a")[:8]
    ]

    ev = Evaluation.objects.filter(class_subject__classroom__year=year)
    teacher_rows = (
        ev.values("class_subject__teacher__username", "class_subject__teacher__first_name", "class_subject__teacher__last_name")
        .annotate(total=Count("id"), pub=Count("id", filter=Q(published=True)))
    )
    teachers = [
        {
            "teacher": (f'{r["class_subject__teacher__first_name"]} {r["class_subject__teacher__last_name"]}'.strip()
                        or r["class_subject__teacher__username"] or "—"),
            "evaluations": r["total"], "published": r["pub"], "pending": r["total"] - r["pub"],
        }
        for r in teacher_rows
    ]

    out = {
        "year": {"id": str(year.pk), "name": year.name, "status": year.status},
        "kpis": {
            "students": Enrollment.objects.filter(year=year, status="active").count(),
            "teachers": User.objects.filter(role="teacher", is_active=True).count(),
            "success_rate": success_rate,
            "average": round(float(totals["avg"]), 1) if totals["avg"] is not None else None,
            "punctuality": punctuality,
        },
        "performance_by_cycle": by_cycle,
        "evolution_by_period": evolution,
        "average_by_class": by_class,
        "attendance_distribution": att_counts,
        "absence_by_class": absence_by_class,
        "teachers_activity": teachers,
    }
    if include_finance:
        from apps.finance.models import Payment, StudentFee
        from apps.finance.views import finance_summary

        summary = finance_summary(year.start_date, year.end_date)
        due = StudentFee.objects.filter(year=year).aggregate(t=Sum(F("amount_due") - F("discount")))["t"] or Decimal(0)
        paid = Payment.objects.filter(student_fee__year=year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
        summary["outstanding_debts"] = float(due - paid)
        out["finance"] = summary
    return out


def compare_years(year_ids):
    from apps.attendance.models import Attendance
    from apps.students.models import Enrollment

    passing = float(School.get().passing_grade)
    rows = []
    for year in AcademicYear.objects.filter(pk__in=year_ids).order_by("start_date"):
        t = _grades(year, {}).aggregate(avg=Avg("percent"), n=Count("id"), ok=Count("id", filter=Q(percent__gte=passing)))
        att = Attendance.objects.filter(date__range=(year.start_date, year.end_date)).aggregate(
            absent=Count("id", filter=Q(status="absent")), total=Count("id"))
        rows.append({
            "year": year.name,
            "students": Enrollment.objects.filter(year=year).count(),
            "average": round(float(t["avg"]), 1) if t["avg"] is not None else None,
            "success_rate": round(100 * t["ok"] / t["n"], 1) if t["n"] else None,
            "absence_rate": round(100 * att["absent"] / att["total"], 1) if att["total"] else None,
        })
    return rows
