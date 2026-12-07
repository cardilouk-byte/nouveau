from rest_framework import serializers

from apps.core.api import check_open

from .models import Budget, Expense, FeeType, OtherIncome, Payment, StudentFee


class FeeTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeType
        fields = "__all__"


class StudentFeeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    fee_name = serializers.CharField(source="fee_type.name", read_only=True)
    paid = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = StudentFee
        fields = ["id", "student", "student_name", "year", "fee_type", "fee_name", "amount_due", "discount",
                  "due_date", "note", "paid", "balance"]

    def validate(self, attrs):
        check_open(attrs.get("year") or self.instance.year)
        due = attrs.get("amount_due", getattr(self.instance, "amount_due", 0))
        disc = attrs.get("discount", getattr(self.instance, "discount", 0))
        if due <= 0 or disc < 0 or disc > due:
            raise serializers.ValidationError("Montant ou remise invalide.")
        return attrs


class PaymentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student_fee.student.full_name", read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "receipt_number", "student_fee", "student_name", "amount", "method", "paid_at",
                  "reference", "note", "received_by", "created_at"]
        read_only_fields = ["receipt_number", "received_by"]

    def validate(self, attrs):
        fee = attrs["student_fee"]
        if attrs["amount"] <= 0:
            raise serializers.ValidationError("Le montant doit être positif.")
        if attrs["amount"] > fee.balance:
            raise serializers.ValidationError(f"Le montant dépasse le solde restant ({fee.balance}).")
        return attrs


class OtherIncomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = OtherIncome
        fields = "__all__"
        read_only_fields = ["recorded_by"]


class ExpenseSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = Expense
        fields = "__all__"
        read_only_fields = ["recorded_by"]


class BudgetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Budget
        fields = "__all__"
