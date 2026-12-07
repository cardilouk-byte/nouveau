from django.contrib import admin

from .models import Budget, Expense, FeeType, OtherIncome, Payment, StudentFee


@admin.register(FeeType)
class FeeTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "default_amount", "level", "active")


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ("receipt_number",)


@admin.register(StudentFee)
class StudentFeeAdmin(admin.ModelAdmin):
    list_display = ("student", "fee_type", "year", "amount_due", "discount", "due_date")
    list_filter = ("year", "fee_type")
    search_fields = ("student__last_name", "student__matricule")
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "student_fee", "amount", "method", "paid_at")
    list_filter = ("method", "paid_at")
    search_fields = ("receipt_number", "reference")
    readonly_fields = ("receipt_number",)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("date", "category", "description", "amount")
    list_filter = ("category", "date")


admin.site.register(OtherIncome)
admin.site.register(Budget)
