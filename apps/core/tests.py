from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from rest_framework.test import APITestCase

from apps.academics.models import Classroom, ClassSubject, Level, Subject
from apps.accounts.models import User
from apps.core.models import AcademicYear, AuditLog, Period
from apps.finance.models import FeeType, StudentFee
from apps.grading.models import Evaluation, Grade
from apps.students.models import Enrollment, Guardian, Student


class BaseSetup(APITestCase):
    def setUp(self):
        self.year = AcademicYear.objects.create(name="2026-2027", start_date=date(2026, 9, 7), end_date=date(2027, 7, 15), status="active")
        self.period = Period.objects.create(year=self.year, name="P1", order=1, start_date=date(2026, 9, 7), end_date=date(2026, 12, 18))
        self.level = Level.objects.create(name="8ème AF", cycle="fundamental", order=1)
        self.classroom = Classroom.objects.create(name="8ème A", level=self.level, year=self.year)
        self.subject = Subject.objects.create(name="Maths")
        self.admin = User.objects.create_superuser("admin", "a@a.a", "pass12345")
        self.teacher = User.objects.create_user("t1", password="pass12345", role="teacher")
        self.other_teacher = User.objects.create_user("t2", password="pass12345", role="teacher")
        self.accountant = User.objects.create_user("acc", password="pass12345", role="accountant")
        self.parent = User.objects.create_user("p1", password="pass12345", role="parent")
        self.cs = ClassSubject.objects.create(classroom=self.classroom, subject=self.subject, teacher=self.teacher, coefficient=2)
        self.s1 = Student.objects.create(first_name="Ana", last_name="A", sex="F")
        self.s2 = Student.objects.create(first_name="Ben", last_name="B", sex="M")
        for s in (self.s1, self.s2):
            Enrollment.objects.create(student=s, classroom=self.classroom)
        Guardian.objects.create(student=self.s1, full_name="Mère A", user=self.parent)
        self.ev = Evaluation.objects.create(class_subject=self.cs, period=self.period, title="D1", max_score=100, published=True)


class PermissionTests(BaseSetup):
    def test_parent_only_sees_own_child(self):
        self.client.force_authenticate(self.parent)
        ids = [s["id"] for s in self.client.get("/api/students/").data["results"]]
        self.assertEqual(ids, [str(self.s1.pk)])

    def test_teacher_cannot_grade_other_class(self):
        self.client.force_authenticate(self.other_teacher)
        r = self.client.post("/api/grades/", {"evaluation": str(self.ev.pk), "student": str(self.s1.pk), "score": 50})
        self.assertIn(r.status_code, (400, 403, 404))

    def test_teacher_can_grade_own_class(self):
        self.client.force_authenticate(self.teacher)
        r = self.client.post("/api/grades/", {"evaluation": str(self.ev.pk), "student": str(self.s1.pk), "score": 80})
        self.assertEqual(r.status_code, 201, r.data)

    def test_score_above_max_rejected(self):
        self.client.force_authenticate(self.teacher)
        r = self.client.post("/api/grades/", {"evaluation": str(self.ev.pk), "student": str(self.s1.pk), "score": 150})
        self.assertEqual(r.status_code, 400)

    def test_accountant_cannot_read_grades(self):
        self.client.force_authenticate(self.accountant)
        self.assertEqual(self.client.get("/api/grades/").status_code, 403)


class BulletinTests(BaseSetup):
    def test_ranking_and_average(self):
        Grade.objects.create(evaluation=self.ev, student=self.s1, score=90)
        Grade.objects.create(evaluation=self.ev, student=self.s2, score=60)
        self.client.force_authenticate(self.admin)
        r = self.client.get(f"/api/students/{self.s1.pk}/bulletin/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["general_average"], 90.0)
        self.assertEqual(r.data["rank"], 1)
        self.assertEqual(self.client.get(f"/api/students/{self.s2.pk}/bulletin/").data["rank"], 2)

    def test_bulletin_pdf_and_verification(self):
        Grade.objects.create(evaluation=self.ev, student=self.s1, score=75)
        self.client.force_authenticate(self.admin)
        r = self.client.get(f"/api/students/{self.s1.pk}/bulletin-pdf/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"%PDF"))
        from apps.students.models import IssuedDocument
        doc = IssuedDocument.objects.get(student=self.s1)
        self.assertEqual(self.client.get(f"/verify/{doc.token}/").status_code, 200)


class FinanceTests(BaseSetup):
    def test_overpayment_rejected_and_receipt_number(self):
        ft = FeeType.objects.create(name="Scolarité", category="tuition", default_amount=1000)
        fee = StudentFee.objects.create(student=self.s1, year=self.year, fee_type=ft, amount_due=1000)
        self.client.force_authenticate(self.accountant)
        ok = self.client.post("/api/payments/", {"student_fee": str(fee.pk), "amount": "400", "method": "cash"})
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertTrue(ok.data["receipt_number"].startswith("REC-"))
        bad = self.client.post("/api/payments/", {"student_fee": str(fee.pk), "amount": "700", "method": "cash"})
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(self.client.delete(f"/api/payments/{ok.data['id']}/").status_code, 405)
        self.assertEqual(fee.balance, Decimal("600"))


class AuditAndYearTests(BaseSetup):
    def test_audit_records_grade_change_and_is_immutable(self):
        self.client.force_authenticate(self.admin)
        g = Grade.objects.create(evaluation=self.ev, student=self.s1, score=65)
        r = self.client.patch(f"/api/grades/{g.pk}/", {"score": 75}, format="json", HTTP_X_AUDIT_REASON="Correction validée")
        self.assertEqual(r.status_code, 200, r.data)
        log = AuditLog.objects.filter(model="grading.Grade", action="update").first()
        self.assertEqual(Decimal(log.old_value["score"]), Decimal("65"))
        self.assertEqual(Decimal(log.new_value["score"]), Decimal("75"))
        self.assertEqual(log.reason, "Correction validée")
        with self.assertRaises(ValidationError):
            log.delete()
        with self.assertRaises(ValidationError):
            AuditLog.objects.all().delete()

    def test_closed_year_blocks_new_grades(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"/api/years/{self.year.pk}/close/").status_code, 200)
        r = self.client.post("/api/grades/", {"evaluation": str(self.ev.pk), "student": str(self.s2.pk), "score": 50})
        self.assertEqual(r.status_code, 400)

    def test_only_one_active_year(self):
        y2 = AcademicYear.objects.create(name="2027-2028", start_date=date(2027, 9, 6), end_date=date(2028, 7, 14), status="active")
        self.year.refresh_from_db()
        self.assertEqual(self.year.status, "closed")
        self.assertEqual(AcademicYear.current(), y2)
