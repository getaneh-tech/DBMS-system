"""Tenant-scoped inventory API views."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.views import APIView

from apps.businesses.models import Branch
from apps.inventory.models import StockBalance, StockMovement
from apps.inventory.serializers import (
    StockAdjustSerializer,
    StockBalanceSerializer,
    StockMovementSerializer,
)
from apps.inventory.services import adjust_stock
from apps.permissions.drf_permissions import require_permission
from apps.products.models import Product
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class BusinessStockBalanceListView(APIView):
    permission_classes = [require_permission("inventory.view", tenant_scoped=True)]

    @extend_schema(tags=["Inventory"], responses={200: StockBalanceSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = (
            StockBalance.objects.filter(tenant=tenant)
            .select_related("product", "branch")
            .order_by("product__name")
        )
        # Ensure tracked products without a StockBalance row yet are also visible
        existing_product_ids = set(qs.values_list("product_id", flat=True))
        missing_products = Product.objects.filter(tenant=tenant, is_tracked=True).exclude(
            id__in=existing_product_ids
        )
        for prod in missing_products:
            StockBalance.objects.get_or_create(
                tenant=tenant,
                product=prod,
                branch=None,
                defaults={"quantity_on_hand": prod.stock_quantity, "reserved_quantity": 0},
            )
        qs = (
            StockBalance.objects.filter(tenant=tenant)
            .select_related("product", "branch")
            .order_by("product__name")
        )
        return success_response(
            StockBalanceSerializer(qs, many=True).data,
            "Inventory balances retrieved.",
        )


class BusinessStockAdjustView(APIView):
    permission_classes = [require_permission("inventory.adjust", tenant_scoped=True)]

    @extend_schema(
        tags=["Inventory"],
        request=StockAdjustSerializer,
        responses={200: StockBalanceSerializer},
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = StockAdjustSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        product = get_object_or_404(Product, id=data["product_id"], tenant=tenant)
        branch = None
        if data.get("branch_id"):
            branch = get_object_or_404(Branch, id=data["branch_id"], tenant=tenant)

        balance = adjust_stock(
            tenant=tenant,
            product=product,
            quantity_delta=data["quantity_delta"],
            movement_type=data["movement_type"],
            reason=data.get("reason", ""),
            branch=branch,
            low_stock_threshold=data.get("low_stock_threshold"),
            actor=request.user,
        )
        return success_response(
            StockBalanceSerializer(balance).data,
            "Stock balance adjusted.",
        )


class BusinessStockMovementListView(APIView):
    permission_classes = [require_permission("inventory.view", tenant_scoped=True)]

    @extend_schema(tags=["Inventory"], responses={200: StockMovementSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = (
            StockMovement.objects.filter(tenant=tenant)
            .select_related("product", "branch", "actor")
            .order_by("-created_at")[:100]
        )
        return success_response(
            StockMovementSerializer(qs, many=True).data,
            "Inventory movements retrieved.",
        )
