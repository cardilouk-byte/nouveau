from rest_framework import serializers

from apps.accounts.models import Role
from apps.core.api import check_open
from apps.students.models import Enrollment

from .models import Answer, Attempt, Choice, Evaluation, Grade, Question, Quiz


class EvaluationSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="class_subject.subject.name", read_only=True)
    classroom_name = serializers.CharField(source="class_subject.classroom.name", read_only=True)
    period_name = serializers.CharField(source="period.name", read_only=True)
    grades_count = serializers.IntegerField(source="grades.count", read_only=True)

    class Meta:
        model = Evaluation
        fields = "__all__"
        read_only_fields = ["published", "published_at", "created_by"]

    def validate(self, attrs):
        cs = attrs.get("class_subject") or self.instance.class_subject
        period = attrs.get("period") or self.instance.period
        check_open(cs.classroom.year)
        if period.year_id != cs.classroom.year_id:
            raise serializers.ValidationError("La période n'appartient pas à l'année de la classe.")
        user = self.context["request"].user
        if user.role == Role.TEACHER and cs.teacher_id != user.id:
            raise serializers.ValidationError("Vous n'enseignez pas cette matière dans cette classe.")
        return attrs


class GradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    max_score = serializers.DecimalField(source="evaluation.max_score", max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = Grade
        fields = ["id", "evaluation", "student", "student_name", "score", "max_score", "percent", "remark", "updated_at"]
        read_only_fields = ["percent"]

    def validate(self, attrs):
        evaluation = attrs.get("evaluation") or self.instance.evaluation
        student = attrs.get("student") or self.instance.student
        score = attrs.get("score", getattr(self.instance, "score", None))
        classroom = evaluation.class_subject.classroom
        check_open(classroom.year)
        user = self.context["request"].user
        if user.role == Role.TEACHER and evaluation.class_subject.teacher_id != user.id:
            raise serializers.ValidationError("Vous ne pouvez saisir que les notes de vos propres classes.")
        if score is not None and (score < 0 or score > evaluation.max_score):
            raise serializers.ValidationError(f"La note doit être comprise entre 0 et {evaluation.max_score}.")
        if not Enrollment.objects.filter(student=student, classroom=classroom, status="active").exists():
            raise serializers.ValidationError("Cet élève n'est pas inscrit dans cette classe.")
        return attrs


# ----- Quiz -----------------------------------------------------------------
class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text", "is_correct"]


class ChoicePublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text"]


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, required=False)

    class Meta:
        model = Question
        fields = ["id", "kind", "text", "points", "order", "numeric_answer", "tolerance", "choices"]


class QuestionPublicSerializer(serializers.ModelSerializer):
    choices = ChoicePublicSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "kind", "text", "points", "order", "choices"]


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, required=False)
    total_points = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = Quiz
        fields = ["id", "evaluation", "duration_minutes", "open_from", "open_until", "max_attempts", "total_points", "questions"]

    def validate(self, attrs):
        evaluation = attrs.get("evaluation") or self.instance.evaluation
        user = self.context["request"].user
        if user.role == Role.TEACHER and evaluation.class_subject.teacher_id != user.id:
            raise serializers.ValidationError("Vous n'enseignez pas cette matière dans cette classe.")
        check_open(evaluation.class_subject.classroom.year)
        return attrs

    def create(self, validated_data):
        questions = validated_data.pop("questions", [])
        quiz = Quiz.objects.create(**validated_data)
        for i, q in enumerate(questions):
            choices = q.pop("choices", [])
            order = q.pop("order", i)
            question = Question.objects.create(quiz=quiz, order=order, **q)
            for c in choices:
                Choice.objects.create(question=question, **c)
        return quiz

    def update(self, instance, validated_data):
        validated_data.pop("questions", None)  # les questions se modifient via l'admin ou en recréant le quiz
        return super().update(instance, validated_data)


class QuizPublicSerializer(serializers.ModelSerializer):
    questions = QuestionPublicSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = ["id", "evaluation", "duration_minutes", "open_from", "open_until", "max_attempts", "questions"]


class AttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attempt
        fields = ["id", "quiz", "student", "started_at", "submitted_at", "score", "status"]
