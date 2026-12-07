from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "apps.core"
    label = "core"
    verbose_name = "Configuration & audit"

    def ready(self):
        from django.apps import apps

        from . import audit

        tracked = {
            "students.Student": None,
            "students.Guardian": None,
            "students.Enrollment": None,
            "students.Transfer": None,
            "grading.Grade": None,
            "grading.Evaluation": None,
            "attendance.Attendance": None,
            "attendance.DisciplineRecord": None,
            "finance.StudentFee": None,
            "finance.Payment": None,
            "finance.Expense": None,
            "finance.OtherIncome": None,
            "academics.ClassSubject": None,
            "core.AcademicYear": None,
            "core.School": None,
            "accounts.User": ["username", "role", "is_active", "email", "access_expires_at"],
        }
        for label, fields in tracked.items():
            audit.register(apps.get_model(label), fields)
