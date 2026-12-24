from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.views import APIView

from apps.businesses.models import Branch
from apps.permissions.drf_permissions import require_permission
from apps.suppliers.models import PurchaseOrder, Supplier
from apps.suppliers.serializers import (
    GoodsReceiptCreateSerializer,
    GoodsReceiptSerializer,
    PurchaseOrderCreateSerializer,
    PurchaseOrderSerializer,
    SupplierPaymentInputSerializer,
    SupplierSerializer,
)
from apps.suppliers.services import (
    create_purchase_order,
    receive_purchase_order_goods,
    record_supplier_payment,
)
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class SupplierListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("suppliers.view", tenant_scoped=True)()]
        return [require_permission("suppliers.manage", tenant_scoped=True)()]

    @extend_schema(tags=["Suppliers"], responses={200: SupplierSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = Supplier.objects.filter(tenant=tenant).order_by("name")
        return success_response(SupplierSerializer(qs, many=True).data, "Suppliers retrieved.")

    @extend_schema(
        tags=["Suppliers"], request=SupplierSerializer, responses={201: SupplierSerializer}
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = SupplierSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        supplier = serializer.save(tenant=tenant)
        return success_response(
            SupplierSerializer(supplier).data,
            "Supplier created.",
            status_code=status.HTTP_201_CREATED,
        )


class SupplierDetailView(APIView):
    permission_classes = [require_permission("suppliers.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Suppliers"], request=SupplierSerializer, responses={200: SupplierSerializer}
    )
    def patch(self, request, supplier_id):
        tenant = resolve_tenant_context(request, required=True)
        supplier = get_object_or_404(Supplier, id=supplier_id, tenant=tenant)
        serializer = SupplierSerializer(supplier, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(SupplierSerializer(supplier).data, "Supplier updated.")


class PurchaseOrderListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("purchases.view", tenant_scoped=True)()]
        return [require_permission("purchases.manage", tenant_scoped=True)()]

    @extend_schema(tags=["Suppliers"], responses={200: PurchaseOrderSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = (
            PurchaseOrder.objects.filter(tenant=tenant)
            .select_related("supplier", "branch")
            .prefetch_related("items", "receipts__items__purchase_order_item", "receipts__received_by")
            .order_by("-created_at")
        )
        return success_response(
            PurchaseOrderSerializer(qs, many=True).data, "Purchase orders retrieved."
        )

    @extend_schema(
        tags=["Suppliers"],
        request=PurchaseOrderCreateSerializer,
        responses={201: PurchaseOrderSerializer},
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = PurchaseOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        supplier = get_object_or_404(Supplier, id=data["supplier_id"], tenant=tenant)
        branch = (
            get_object_or_404(Branch, id=data["branch_id"], tenant=tenant)
            if data.get("branch_id")
            else None
        )
        po = create_purchase_order(
            tenant=tenant,
            supplier=supplier,
            items_data=data["items"],
            branch=branch,
            expected_date=data.get("expected_date"),
            notes=data.get("notes", ""),
            status=data["status"],
            actor=request.user,
        )
        fresh = (
            PurchaseOrder.objects.select_related("supplier", "branch")
            .prefetch_related("items", "receipts__items__purchase_order_item", "receipts__received_by")
            .get(id=po.id)
        )
        return success_response(
            PurchaseOrderSerializer(fresh).data,
            "Purchase order created.",
            status_code=status.HTTP_201_CREATED,
        )


class PurchaseOrderReceiveView(APIView):
    permission_classes = [require_permission("purchases.receive", tenant_scoped=True)]

    @extend_schema(
        tags=["Suppliers"],
        request=GoodsReceiptCreateSerializer,
        responses={201: GoodsReceiptSerializer},
    )
    def post(self, request, po_id):
        tenant = resolve_tenant_context(request, required=True)
        po = get_object_or_404(PurchaseOrder, id=po_id, tenant=tenant)
        serializer = GoodsReceiptCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        receipt = receive_purchase_order_goods(
            tenant=tenant,
            purchase_order=po,
            receipt_items=serializer.validated_data["items"],
            notes=serializer.validated_data.get("notes", ""),
            actor=request.user,
        )
        return success_response(
            GoodsReceiptSerializer(receipt).data,
            "Goods received and inventory updated.",
            status_code=status.HTTP_201_CREATED,
        )


class PurchaseOrderPaymentView(APIView):
    permission_classes = [require_permission("purchases.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Suppliers"],
        request=SupplierPaymentInputSerializer,
        responses={200: PurchaseOrderSerializer},
    )
    def post(self, request, po_id):
        tenant = resolve_tenant_context(request, required=True)
        po = get_object_or_404(PurchaseOrder, id=po_id, tenant=tenant)
        serializer = SupplierPaymentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = record_supplier_payment(
            tenant=tenant,
            purchase_order=po,
            amount=serializer.validated_data["amount"],
            actor=request.user,
        )
        fresh = (
            PurchaseOrder.objects.select_related("supplier", "branch")
            .prefetch_related("items", "receipts__items__purchase_order_item", "receipts__received_by")
            .get(id=updated.id)
        )
        return success_response(
            PurchaseOrderSerializer(fresh).data,
            "Supplier payment recorded.",
        )
