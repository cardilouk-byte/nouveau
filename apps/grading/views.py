from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import status as http
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import ADMIN, INSPECTOR, PARENT, SECRETARY, STUDENT, TEACHER
from apps.academics.scope import visible_classrooms
from apps.core.api import BaseViewSet, check_open
from apps.students.models import Enrollment
from apps.students.scope import scoped_students

from .models import Attempt, Answer, Evaluation, Grade, Quiz
from .serializers import (
    AttemptSerializer, EvaluationSerializer, GradeSerializer, QuizPublicSerializer, QuizSerializer,
)

STAFF_READ = {ADMIN, SECRETARY, TEACHER, INSPECTOR}


class EvaluationViewSet(BaseViewSet):
    queryset = Evaluation.objects.select_related("class_subject__subject", "class_subject__classroom", "period")
    serializer_class = EvaluationSerializer
    read_roles = STAFF_READ | {PARENT, STUDENT}
    write_roles = {ADMIN, TEACHER}
    action_roles = {"publish": {ADMIN, TEACHER}, "unpublish": {ADMIN}}
    filterset_fields = ["class_subject", "class_subject__classroom", "period", "kind", "published"]
    search_fields = ["title"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role in (PARENT, STUDENT):
            classes = Enrollment.objects.filter(student__in=scoped_students(user)).values("classroom")
            return qs.filter(published=True, class_subject__classroom__in=classes)
        if user.role == TEACHER:
            return qs.filter(class_subject__teacher=user)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        ev = self.get_object()
        check_open(ev.class_subject.classroom.year)
        ev.published = True
        ev.published_at = timezone.now()
        ev.save()
        return Response(EvaluationSerializer(ev, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def unpublish(self, request, pk=None):
        ev = self.get_object()
        check_open(ev.class_subject.classroom.year)
        ev.published = False
        ev.published_at = None
        ev.save()
        return Response(EvaluationSerializer(ev, context={"request": request}).data)


class GradeViewSet(BaseViewSet):
    queryset = Grade.objects.select_related("evaluation", "student")
    serializer_class = GradeSerializer
    read_roles = STAFF_READ | {PARENT, STUDENT}
    write_roles = {ADMIN, TEACHER}
    action_roles = {"bulk": {ADMIN, TEACHER}}
    filterset_fields = ["evaluation", "student", "evaluation__class_subject", "evaluation__period"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role in (PARENT, STUDENT):
            return qs.filter(evaluation__published=True, student__in=scoped_students(user))
        if user.role == TEACHER:
            return qs.filter(evaluation__class_subject__teacher=user)
        return qs

    def perform_create(self, serializer):
        serializer.save(entered_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(entered_by=self.request.user)

    @action(detail=False, methods=["post"])
    def bulk(self, request):
        """Saisie en lot : {"evaluation": "<id>", "grades": [{"student": "<id>", "score": 75, "remark": ""}]}"""
        ev = Evaluation.objects.filter(pk=request.data.get("evaluation")).first()
        if not ev:
            raise ValidationError("Évaluation introuvable.")
        saved, errors = [], []
        with transaction.atomic():
            for row in request.data.get("grades", []):
                existing = Grade.objects.filter(evaluation=ev, student=row.get("student")).first()
                ser = GradeSerializer(
                    existing, data={"evaluation": str(ev.pk), **row}, partial=existing is not None,
                    context={"request": request},
                )
                if ser.is_valid():
                    ser.save(entered_by=request.user)
                    saved.append(row.get("student"))
                else:
                    errors.append({"student": row.get("student"), "errors": ser.errors})
            if errors:
                transaction.set_rollback(True)
        if errors:
            return Response({"saved": [], "errors": errors}, status=http.HTTP_400_BAD_REQUEST)
        return Response({"saved": saved, "errors": []})


class QuizViewSet(BaseViewSet):
    queryset = Quiz.objects.select_related("evaluation__class_subject").prefetch_related("questions__choices")
    read_roles = STAFF_READ | {STUDENT}
    write_roles = {ADMIN, TEACHER}
    action_roles = {"start": {STUDENT}}
    filterset_fields = ["evaluation", "evaluation__class_subject__classroom"]

    def get_serializer_class(self):
        if self.request.user.role == STUDENT:
            return QuizPublicSerializer
        return QuizSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == STUDENT:
            classes = Enrollment.objects.filter(student__user=user, status="active").values("classroom")
            return qs.filter(evaluation__published=False, evaluation__class_subject__classroom__in=classes)
        if user.role == TEACHER:
            return qs.filter(evaluation__class_subject__teacher=user)
        return qs

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        quiz = self.get_object()
        student = getattr(request.user, "student_profile", None)
        if student is None:
            raise PermissionDenied("Ce compte n'est lié à aucun élève.")
        now = timezone.now()
        if (quiz.open_from and now < quiz.open_from) or (quiz.open_until and now > quiz.open_until):
            raise ValidationError("Ce quiz n'est pas ouvert actuellement.")
        used = Attempt.objects.filter(quiz=quiz, student=student).count()
        if used >= quiz.max_attempts:
            raise ValidationError("Nombre maximal de tentatives atteint.")
        attempt = Attempt.objects.create(quiz=quiz, student=student)
        return Response({
            "attempt": str(attempt.pk),
            "duration_minutes": quiz.duration_minutes,
            "quiz": QuizPublicSerializer(quiz, context={"request": request}).data,
        }, status=http.HTTP_201_CREATED)


class AttemptViewSet(BaseViewSet):
    queryset = Attempt.objects.select_related("quiz", "student")
    serializer_class = AttemptSerializer
    http_method_names = ["get", "post", "head", "options"]
    read_roles = STAFF_READ | {STUDENT}
    write_roles = set()
    action_roles = {"submit": {STUDENT}, "grade_open": {ADMIN, TEACHER}}
    filterset_fields = ["quiz", "student", "status"]

    def create(self, request, *args, **kwargs):
        raise PermissionDenied("Utilisez /quizzes/{id}/start/.")

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == STUDENT:
            return qs.filter(student__user=user)
        if user.role == TEACHER:
            return qs.filter(quiz__evaluation__class_subject__teacher=user)
        return qs

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """
        Corps: {"answers": [{"question": id, "choice": id} | {"question": id, "text": "..."} | {"question": id, "value": 12.5}]}
        Correction automatique des QCM / vrai-faux / numériques ; les questions ouvertes restent à corriger.
        """
        attempt = self.get_object()
        if attempt.status != Attempt.Status.IN_PROGRESS:
            raise ValidationError("Cette tentative est déjà remise.")
        quiz = attempt.quiz
        now = timezone.now()
        limit = attempt.started_at + timedelta(minutes=quiz.duration_minutes, seconds=30)
        if now > limit:
            raise ValidationError("Temps écoulé : la tentative ne peut plus être remise.")

        questions = {str(q.pk): q for q in quiz.questions.prefetch_related("choices")}
        has_open = False
        with transaction.atomic():
            for row in request.data.get("answers", []):
                q = questions.get(str(row.get("question")))
                if q is None:
                    continue
                ans, _ = Answer.objects.get_or_create(attempt=attempt, question=q)
                points = None
                if q.kind in ("mcq", "tf"):
                    choice = q.choices.filter(pk=row.get("choice")).first()
                    ans.choice = choice
                    points = q.points if choice and choice.is_correct else Decimal(0)
                elif q.kind == "numeric":
                    try:
                        value = Decimal(str(row.get("value")))
                    except Exception:
                        value = None
                    ans.numeric_value = value
                    ok = value is not None and q.numeric_answer is not None and abs(value - q.numeric_answer) <= q.tolerance
                    points = q.points if ok else Decimal(0)
                else:
                    ans.text = str(row.get("text", ""))[:5000]
                    has_open = True
                ans.points_awarded = points
                ans.save()
            # questions ouvertes sans réponse => à corriger aussi
            if any(q.kind == "open" for q in questions.values()):
                has_open = True
            attempt.submitted_at = now
            attempt.status = Attempt.Status.SUBMITTED if has_open else Attempt.Status.GRADED
            attempt.score = sum((a.points_awarded or Decimal(0) for a in attempt.answers.all()), Decimal(0))
            attempt.save()
            if attempt.status == Attempt.Status.GRADED:
                _record_grade(attempt)
        return Response(AttemptSerializer(attempt).data)

    @action(detail=True, methods=["post"], url_path="grade-open")
    def grade_open(self, request, pk=None):
        """Correction manuelle : {"points": {"<question_id>": 3.5, ...}}"""
        attempt = self.get_object()
        with transaction.atomic():
            for qid, pts in request.data.get("points", {}).items():
                ans = attempt.answers.filter(question_id=qid, question__kind="open").first()
                if ans is None:
                    continue
                pts = Decimal(str(pts))
                if pts < 0 or pts > ans.question.points:
                    raise ValidationError(f"Points invalides pour la question {qid}.")
                ans.points_awarded = pts
                ans.save()
            pending = attempt.answers.filter(question__kind="open", points_awarded__isnull=True).exists()
            unanswered = attempt.quiz.questions.filter(kind="open").exclude(answers__attempt=attempt).exists()
            attempt.score = sum((a.points_awarded or Decimal(0) for a in attempt.answers.all()), Decimal(0))
            if not pending and not unanswered:
                attempt.status = Attempt.Status.GRADED
                _record_grade(attempt)
            attempt.save()
        return Response(AttemptSerializer(attempt).data)


def _record_grade(attempt):
    """Convertit le score du quiz en note de l'évaluation (barème = note maximale)."""
    ev = attempt.quiz.evaluation
    total = attempt.quiz.total_points or Decimal(1)
    best = max(
        (a.score for a in Attempt.objects.filter(quiz=attempt.quiz, student=attempt.student, status="graded") if a.score is not None),
        default=attempt.score,
    )
    score = (best * ev.max_score / total).quantize(Decimal("0.01"))
    grade, _ = Grade.objects.get_or_create(evaluation=ev, student=attempt.student, defaults={"score": score})
    grade.score = score
    grade.save()
