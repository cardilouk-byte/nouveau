"""Calculs de moyennes, classements et bulletins."""
from collections import defaultdict
from decimal import Decimal

from django.db.models import Avg, Count, Q

from apps.academics.models import Classroom
from apps.core.models import AcademicYear, Period, School
from apps.students.models import Enrollment

from .models import Grade


def appreciation(avg):
    if avg is None:
        return "—"
    if avg >= 90:
        return "Excellent"
    if avg >= 80:
        return "Très bien"
    if avg >= 70:
        return "Bien"
    if avg >= 60:
        return "Assez bien"
    if avg >= 50:
        return "Passable"
    return "Insuffisant"


def class_averages(classroom, period=None):
    """
    Moyenne par matière (moyenne des % des évaluations publiées) et moyenne générale
    pondérée par les coefficients, pour tous les élèves actifs de la classe, en 1 requête.
    """
    coefs = {cs.id: float(cs.coefficient) for cs in classroom.class_subjects.all()}
    grades = Grade.objects.filter(
        evaluation__class_subject__classroom=classroom, evaluation__published=True,
    )
    if period is not None:
        grades = grades.filter(evaluation__period=period)
    rows = grades.values("student_id", "evaluation__class_subject_id").annotate(avg=Avg("percent"))

    acc = defaultdict(lambda: {"sum": 0.0, "weight": 0.0, "subjects": {}})
    for r in rows:
        cs_id = r["evaluation__class_subject_id"]
        avg = float(r["avg"])
        entry = acc[r["student_id"]]
        entry["subjects"][cs_id] = round(avg, 2)
        w = coefs.get(cs_id, 1.0)
        entry["sum"] += avg * w
        entry["weight"] += w

    result = {}
    for sid, e in acc.items():
        general = round(e["sum"] / e["weight"], 2) if e["weight"] else None
        result[sid] = {"general": general, "subjects": e["subjects"]}
    return result


def ranking(averages):
    """Classement 1..n (ex-aequo possibles) à partir de class_averages()."""
    scored = sorted(
        ((sid, v["general"]) for sid, v in averages.items() if v["general"] is not None),
        key=lambda t: -t[1],
    )
    ranks, last, last_rank = {}, None, 0
    for i, (sid, g) in enumerate(scored, start=1):
        if g != last:
            last_rank = i
            last = g
        ranks[sid] = last_rank
    return ranks, len(scored)


def _uuid_or_none(value):
    import uuid

    try:
        return uuid.UUID(str(value)) if value else None
    except ValueError:
        return None


def compute_bulletin(student, period_id=None, year_id=None):
    from apps.attendance.models import Attendance

    period_id, year_id = _uuid_or_none(period_id), _uuid_or_none(year_id)

    qs = student.enrollments.select_related("classroom", "classroom__level", "year")
    if year_id:
        enrollment = qs.filter(year_id=year_id).first()
    else:
        enrollment = qs.filter(status="active").order_by("-year__start_date").first() or qs.order_by("-year__start_date").first()
    if enrollment is None:
        return None

    period = Period.objects.filter(pk=period_id, year=enrollment.year).first() if period_id else None
    classroom = enrollment.classroom
    averages = class_averages(classroom, period)
    ranks, ranked_total = ranking(averages)
    mine = averages.get(student.pk, {"general": None, "subjects": {}})
    passing = float(School.get().passing_grade)

    # moyenne de classe par matière
    class_subject_avg = defaultdict(list)
    for v in averages.values():
        for cs_id, a in v["subjects"].items():
            class_subject_avg[cs_id].append(a)

    subjects = []
    for cs in classroom.class_subjects.select_related("subject", "teacher"):
        values = class_subject_avg.get(cs.id, [])
        subjects.append({
            "subject": cs.subject.name,
            "teacher": cs.teacher.get_full_name() if cs.teacher else "",
            "coefficient": float(cs.coefficient),
            "average": mine["subjects"].get(cs.id),
            "class_average": round(sum(values) / len(values), 2) if values else None,
        })

    start = period.start_date if period else enrollment.year.start_date
    end = period.end_date if period else enrollment.year.end_date
    att = Attendance.objects.filter(student=student, date__range=(start, end)).aggregate(
        absences=Count("id", filter=Q(status="absent")),
        lates=Count("id", filter=Q(status="late")),
    )
    general = mine["general"]
    return {
        "student": {"id": str(student.pk), "matricule": student.matricule, "name": student.full_name},
        "year": enrollment.year.name,
        "period": period.name if period else None,
        "classroom": classroom.name,
        "subjects": subjects,
        "general_average": general,
        "rank": ranks.get(student.pk),
        "ranked_students": ranked_total,
        "appreciation": appreciation(general),
        "decision": None if general is None else ("Admis" if general >= passing else "À reprendre / rattrapage"),
        "absences": att["absences"],
        "lates": att["lates"],
    }


def risk_students(year=None, threshold=None, limit=30):
    """Élèves à risque : moyenne faible ou nombreuses absences."""
    from apps.attendance.models import Attendance

    year = year or AcademicYear.current()
    if year is None:
        return []
    threshold = threshold if threshold is not None else float(School.get().passing_grade)
    out = []
    for classroom in Classroom.objects.filter(year=year):
        averages = class_averages(classroom)
        abs_counts = dict(
            Attendance.objects.filter(classroom=classroom, status="absent")
            .values_list("student_id").annotate(n=Count("id"))
        )
        names = {
            e.student_id: e.student
            for e in Enrollment.objects.filter(classroom=classroom, status="active").select_related("student")
        }
        for sid, student in names.items():
            avg = averages.get(sid, {}).get("general")
            absences = abs_counts.get(sid, 0)
            reasons = []
            if avg is not None and avg < threshold:
                reasons.append(f"moyenne {avg}% < {threshold:g}%")
            if absences >= 5:
                reasons.append(f"{absences} absences")
            if reasons:
                out.append({
                    "student_id": str(sid), "name": student.full_name, "matricule": student.matricule,
                    "classroom": classroom.name, "average": avg, "absences": absences,
                    "reasons": reasons,
                })
    out.sort(key=lambda r: (r["average"] is None, r["average"] if r["average"] is not None else 0))
    return out[:limit]
