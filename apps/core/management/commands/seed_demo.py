import random
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

PASSWORD = "demo1234"
FIRST = ["Jean", "Marie", "Pierre", "Rose", "Wilson", "Nadège", "Kervens", "Stéphanie", "Mackenson", "Fabiola", "Daniel", "Widlyne"]
LAST = ["Joseph", "Pierre", "Louis", "Jean-Baptiste", "Charles", "Saint-Fleur", "Désir", "Étienne", "Paul", "Célestin"]


class Command(BaseCommand):
    help = "Crée des données de démonstration (école, classes, élèves, notes, paiements...)."

    @transaction.atomic
    def handle(self, *args, **opts):
        from apps.academics.models import Classroom, ClassSubject, Level, Subject
        from apps.attendance.models import Attendance
        from apps.core.models import AcademicYear, Period, School
        from apps.finance.models import Expense, FeeType, Payment, StudentFee
        from apps.grading.models import Choice, Evaluation, Grade, Question, Quiz
        from apps.students.models import Enrollment, Guardian, Student

        random.seed(7)
        User = get_user_model()
        call_command("setup_roles", verbosity=0)

        school = School.get()
        school.name, school.motto, school.commune = "Collège Démo SmartSchool", "Savoir, discipline, avenir", "Delmas"
        school.save()

        year, _ = AcademicYear.objects.get_or_create(
            name="2026-2027", defaults=dict(start_date=date(2026, 9, 7), end_date=date(2027, 7, 15), status="active"))
        AcademicYear.objects.get_or_create(
            name="2025-2026", defaults=dict(start_date=date(2025, 9, 8), end_date=date(2026, 7, 15), status="closed"))
        periods = []
        for order, (name, s, e) in enumerate([
            ("Période 1", date(2026, 9, 7), date(2026, 12, 18)),
            ("Période 2", date(2027, 1, 4), date(2027, 3, 26)),
            ("Période 3", date(2027, 4, 5), date(2027, 7, 9)),
        ], start=1):
            p, _ = Period.objects.get_or_create(year=year, order=order, defaults=dict(name=name, start_date=s, end_date=e))
            periods.append(p)

        def mk(username, role, first, last, **extra):
            u, created = User.objects.get_or_create(
                username=username, defaults=dict(role=role, first_name=first, last_name=last, email=f"{username}@demo.local", **extra))
            if created:
                u.set_password(PASSWORD)
                u.save()
            return u

        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@demo.local", PASSWORD)
        from django.utils import timezone
        t_math = mk("prof.math", "teacher", "Jacques", "Mathieu")
        t_fr = mk("prof.francais", "teacher", "Carline", "Dorvil")
        t_en = mk("prof.anglais", "teacher", "Samuel", "Bien-Aimé")
        mk("secretaire", "secretary", "Mirlande", "Noël")
        accountant = mk("comptable", "accountant", "Guy", "Fleury")
        mk("inspecteur", "inspector", "Inspecteur", "MENFP", access_expires_at=timezone.now() + timedelta(days=30))
        parent = mk("parent1", "parent", "Parent", "Démo")
        student_user = mk("eleve1", "student", "Élève", "Démo")

        levels = {}
        for order, (name, cycle) in enumerate([("Grande section", "preschool"), ("7ème AF", "fundamental"),
                                               ("8ème AF", "fundamental"), ("9ème AF", "fundamental"), ("NS I", "secondary")], start=1):
            levels[name], _ = Level.objects.get_or_create(name=name, defaults=dict(cycle=cycle, order=order))

        subjects = {}
        for name, code in [("Mathématiques", "MATH"), ("Français", "FR"), ("Sciences", "SCI"), ("Histoire", "HIST"), ("Anglais", "ANG")]:
            subjects[name], _ = Subject.objects.get_or_create(name=name, defaults=dict(code=code))
        teacher_of = {"Mathématiques": t_math, "Sciences": t_math, "Français": t_fr, "Histoire": t_fr, "Anglais": t_en}
        coef = {"Mathématiques": 3, "Français": 3, "Sciences": 2, "Histoire": 1, "Anglais": 2}

        fee_reg, _ = FeeType.objects.get_or_create(name="Inscription", defaults=dict(category="registration", default_amount=1500))
        fee_tuition, _ = FeeType.objects.get_or_create(name="Scolarité – Période 1", defaults=dict(category="tuition", default_amount=5000))

        classes = []
        for lvl in ("7ème AF", "8ème AF"):
            c, _ = Classroom.objects.get_or_create(name=f"{lvl} A", year=year, defaults=dict(level=levels[lvl], capacity=40, homeroom_teacher=t_fr))
            classes.append(c)
            for sname, subj in subjects.items():
                ClassSubject.objects.get_or_create(classroom=c, subject=subj, defaults=dict(teacher=teacher_of[sname], coefficient=coef[sname]))

        if Student.objects.exists():
            self.stdout.write("Des élèves existent déjà : données d'élèves non recréées.")
        else:
            first_student = None
            for c in classes:
                for i in range(10):
                    sex = random.choice(["M", "F"])
                    s = Student.objects.create(first_name=random.choice(FIRST), last_name=random.choice(LAST), sex=sex,
                                               birth_date=date(2012, 1, 1) + timedelta(days=random.randint(0, 900)),
                                               birth_place="Port-au-Prince", commune="Delmas")
                    Enrollment.objects.create(student=s, classroom=c)
                    g = Guardian.objects.create(student=s, full_name=f"Tuteur de {s.first_name}", relation="mother",
                                                phone="+509 3700 0000", is_primary=True)
                    if first_student is None:
                        first_student = s
                        g.user = parent
                        g.save()
                        s.user = student_user
                        s.save()
                    # frais et paiements
                    reg = StudentFee.objects.create(student=s, year=year, fee_type=fee_reg, amount_due=1500)
                    Payment.objects.create(student_fee=reg, amount=1500, method="cash", received_by=accountant)
                    tui = StudentFee.objects.create(student=s, year=year, fee_type=fee_tuition, amount_due=5000, due_date=date(2026, 10, 15))
                    if random.random() < 0.7:
                        Payment.objects.create(student_fee=tui, amount=random.choice([2500, 5000]), method=random.choice(["cash", "moncash", "bank"]),
                                               received_by=accountant)
                # évaluations et notes
                students = [e.student for e in c.enrollments.select_related("student")]
                for cs in c.class_subjects.all():
                    for title, kind in (("Devoir 1", "homework"), ("Composition 1", "composition")):
                        ev = Evaluation.objects.create(class_subject=cs, period=periods[0], title=title, kind=kind, max_score=100,
                                                       date=date(2026, 10, 20), published=True)
                        for s in students:
                            Grade.objects.create(evaluation=ev, student=s, score=random.randint(35, 98))
                # présences
                for s in students:
                    for d in range(10):
                        status = random.choices(["present", "absent", "late"], [80, 12, 8])[0]
                        Attendance.objects.update_or_create(
                            student=s, date=date(2026, 10, 1) + timedelta(days=d),
                            defaults=dict(classroom=c, status=status, minutes_late=10 if status == "late" else 0))

            # quiz de démonstration (non publié) pour 8ème AF A
            c8 = Classroom.objects.get(name="8ème AF A", year=year)
            cs_math = ClassSubject.objects.get(classroom=c8, subject=subjects["Mathématiques"])
            ev = Evaluation.objects.create(class_subject=cs_math, period=periods[0], title="Quiz algèbre", kind="quiz", max_score=100, published=False)
            quiz = Quiz.objects.create(evaluation=ev, duration_minutes=30, max_attempts=2)
            for n, (text, answers, good) in enumerate([
                ("Combien font 7 × 8 ?", ["54", "56", "58"], 1),
                ("Résoudre : 2x + 4 = 10. x = ?", ["2", "3", "4"], 1),
                ("Un triangle a trois côtés.", ["Vrai", "Faux"], 0),
            ]):
                q = Question.objects.create(quiz=quiz, kind="tf" if len(answers) == 2 else "mcq", text=text, points=10, order=n)
                for j, a in enumerate(answers):
                    Choice.objects.create(question=q, text=a, is_correct=(j == good))

        for cat, desc, amount in [("electricity", "Facture EDH", 8500), ("supplies", "Craies et cahiers", 4200),
                                  ("teacher_salary", "Salaires – novembre", 65000)]:
            Expense.objects.get_or_create(category=cat, description=desc, defaults=dict(amount=amount, year=year, date=date(2026, 11, 28)))

        self.stdout.write(self.style.SUCCESS("Données de démonstration prêtes."))
        self.stdout.write(f"Comptes (mot de passe: {PASSWORD}) : admin, prof.math, prof.francais, prof.anglais, "
                          "secretaire, comptable, inspecteur, parent1, eleve1")
