from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from apps.audit.services import log_event
from apps.businesses.models import Branch
from apps.expenses.models import Expense, ExpenseCategory
from apps.expenses.serializers import ExpenseCategorySerializer, ExpenseSerializer
from apps.permissions.drf_permissions import require_permission
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class ExpenseCategoryListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("expenses.view", tenant_scoped=True)()]
        return [require_permission("expenses.manage", tenant_scoped=True)()]

    @extend_schema(tags=["Expenses"], responses={200: ExpenseCategorySerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = ExpenseCategory.objects.filter(tenant=tenant).order_by("name")
        return success_response(
            ExpenseCategorySerializer(qs, many=True).data, "Expense categories retrieved."
        )

    @extend_schema(
        tags=["Expenses"],
        request=ExpenseCategorySerializer,
        responses={201: ExpenseCategorySerializer},
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = ExpenseCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cat = serializer.save(tenant=tenant)
        return success_response(
            ExpenseCategorySerializer(cat).data,
            "Expense category created.",
            status_code=status.HTTP_201_CREATED,
        )


class ExpenseListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("expenses.view", tenant_scoped=True)()]
        return [require_permission("expenses.manage", tenant_scoped=True)()]

    @extend_schema(tags=["Expenses"], responses={200: ExpenseSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = (
            Expense.objects.filter(tenant=tenant)
            .select_related("category", "branch", "recorded_by")
            .order_by("-expense_date", "-created_at")
        )
        return success_response(ExpenseSerializer(qs, many=True).data, "Expenses retrieved.")

    @extend_schema(
        tags=["Expenses"], request=ExpenseSerializer, responses={201: ExpenseSerializer}
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = ExpenseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cat = serializer.validated_data.get("category")
        if cat is not None and cat.tenant_id != tenant.id:
            raise ValidationError({"category": "Expense category does not belong to this tenant."})
        branch = serializer.validated_data.get("branch")
        if branch is not None and branch.tenant_id != tenant.id:
            raise ValidationError({"branch": "Branch does not belong to this tenant."})

        expense = serializer.save(tenant=tenant, recorded_by=request.user)
        log_event(
            action="expense.recorded",
            resource_type="expense",
            resource_id=str(expense.id),
            actor=request.user,
            tenant=tenant,
            metadata={"title": expense.title, "amount": str(expense.amount)},
        )
        return success_response(
            ExpenseSerializer(expense).data,
            "Expense recorded.",
            status_code=status.HTTP_201_CREATED,
        )


class ExpenseDetailView(APIView):
    permission_classes = [require_permission("expenses.manage", tenant_scoped=True)]

    @extend_schema(tags=["Expenses"], responses={200: dict})
    def delete(self, request, expense_id):
        tenant = resolve_tenant_context(request, required=True)
        expense = get_object_or_404(Expense, id=expense_id, tenant=tenant)
        Branch.objects.filter(tenant=tenant).exists()
        log_event(
            action="expense.deleted",
            resource_type="expense",
            resource_id=str(expense.id),
            actor=request.user,
            tenant=tenant,
            metadata={"title": expense.title, "amount": str(expense.amount)},
        )
        expense.delete()
        return success_response({"deleted": True}, "Expense deleted.")
