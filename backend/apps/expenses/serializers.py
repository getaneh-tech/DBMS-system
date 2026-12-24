from rest_framework import serializers

from apps.expenses.models import Expense, ExpenseCategory


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ["id", "tenant", "name", "description", "is_active", "created_at"]
        read_only_fields = ["id", "tenant", "created_at"]


class ExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    recorded_by_email = serializers.EmailField(
        source="recorded_by.email", read_only=True, default=None
    )

    class Meta:
        model = Expense
        fields = [
            "id",
            "tenant",
            "category",
            "category_name",
            "branch",
            "branch_name",
            "title",
            "amount",
            "currency",
            "expense_date",
            "payee",
            "payment_method",
            "reference_number",
            "notes",
            "recorded_by_email",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "created_at", "updated_at"]
