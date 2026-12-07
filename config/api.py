from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.academics import views as academics
from apps.accounts.views import UserViewSet
from apps.ai import views as ai
from apps.attendance import views as attendance
from apps.core import exports, sync, views as core
from apps.finance import views as finance
from apps.grading import views as grading
from apps.students import views as students

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("years", core.AcademicYearViewSet, basename="year")
router.register("periods", core.PeriodViewSet, basename="period")
router.register("audit", core.AuditLogViewSet, basename="audit")
router.register("levels", academics.LevelViewSet, basename="level")
router.register("classrooms", academics.ClassroomViewSet, basename="classroom")
router.register("subjects", academics.SubjectViewSet, basename="subject")
router.register("class-subjects", academics.ClassSubjectViewSet, basename="classsubject")
router.register("students", students.StudentViewSet, basename="student")
router.register("guardians", students.GuardianViewSet, basename="guardian")
router.register("enrollments", students.EnrollmentViewSet, basename="enrollment")
router.register("transfers", students.TransferViewSet, basename="transfer")
router.register("student-documents", students.StudentDocumentViewSet, basename="studentdocument")
router.register("evaluations", grading.EvaluationViewSet, basename="evaluation")
router.register("grades", grading.GradeViewSet, basename="grade")
router.register("quizzes", grading.QuizViewSet, basename="quiz")
router.register("attempts", grading.AttemptViewSet, basename="attempt")
router.register("attendance", attendance.AttendanceViewSet, basename="attendance")
router.register("discipline", attendance.DisciplineViewSet, basename="discipline")
router.register("fee-types", finance.FeeTypeViewSet, basename="feetype")
router.register("fees", finance.StudentFeeViewSet, basename="fee")
router.register("payments", finance.PaymentViewSet, basename="payment")
router.register("other-income", finance.OtherIncomeViewSet, basename="otherincome")
router.register("expenses", finance.ExpenseViewSet, basename="expense")
router.register("budgets", finance.BudgetViewSet, basename="budget")

urlpatterns = [
    path("school/", core.SchoolView.as_view()),
    path("dashboard/stats/", core.DashboardStatsView.as_view()),
    path("reports/summary-pdf/", core.StatsReportPdfView.as_view()),
    path("export/<str:kind>/", exports.ExportView.as_view()),
    path("finance/summary/", finance.FinanceSummaryView.as_view()),
    path("finance/cash-journal/", finance.CashJournalView.as_view()),
    path("sync/pull/", sync.SyncPullView.as_view()),
    path("sync/push/", sync.SyncPushView.as_view()),
    path("ai/ask/", ai.AskView.as_view()),
    path("ai/risks/", ai.RisksView.as_view()),
    path("", include(router.urls)),
]
