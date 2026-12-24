from decimal import Decimal

from rest_framework import serializers

from apps.suppliers.models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseOrderStatus,
    Supplier,
)


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            "id",
            "tenant",
            "name",
            "contact_person",
            "email",
            "phone_number",
            "city",
            "address_line",
            "payment_terms",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "created_at", "updated_at"]


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "unit_cost",
            "quantity_ordered",
            "quantity_received",
            "line_total",
        ]


class GoodsReceiptItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(
        source="purchase_order_item.product_name", read_only=True
    )

    class Meta:
        model = GoodsReceiptItem
        fields = ["id", "purchase_order_item", "product_name", "quantity_received"]


class GoodsReceiptSerializer(serializers.ModelSerializer):
    items = GoodsReceiptItemSerializer(many=True, read_only=True)
    received_by_email = serializers.EmailField(
        source="received_by.email", read_only=True, default=None
    )

    class Meta:
        model = GoodsReceipt
        fields = [
            "id",
            "receipt_number",
            "received_by_email",
            "notes",
            "items",
            "received_at",
        ]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    items = PurchaseOrderItemSerializer(many=True, read_only=True)
    receipts = GoodsReceiptSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "tenant",
            "supplier",
            "supplier_name",
            "branch",
            "branch_name",
            "po_number",
            "status",
            "payment_status",
            "currency",
            "total_amount",
            "amount_paid",
            "expected_date",
            "notes",
            "items",
            "receipts",
            "created_at",
            "updated_at",
        ]


class PurchaseOrderItemInputSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.00"))
    quantity_ordered = serializers.IntegerField(min_value=1)


class PurchaseOrderCreateSerializer(serializers.Serializer):
    supplier_id = serializers.UUIDField()
    branch_id = serializers.UUIDField(required=False, allow_null=True)
    expected_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(
        choices=[PurchaseOrderStatus.DRAFT, PurchaseOrderStatus.ORDERED],
        default=PurchaseOrderStatus.ORDERED,
    )
    items = PurchaseOrderItemInputSerializer(many=True, min_length=1)


class GoodsReceiptItemInputSerializer(serializers.Serializer):
    purchase_order_item_id = serializers.UUIDField()
    quantity_received = serializers.IntegerField(min_value=1)


class GoodsReceiptCreateSerializer(serializers.Serializer):
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    items = GoodsReceiptItemInputSerializer(many=True, min_length=1)


class SupplierPaymentInputSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
