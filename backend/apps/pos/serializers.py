from decimal import Decimal

from rest_framework import serializers

from apps.pos.models import POSSale, POSSaleItem, POSSession, POSTenderMethod


class POSSessionSerializer(serializers.ModelSerializer):
    opened_by_email = serializers.EmailField(source="opened_by.email", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = POSSession
        fields = [
            "id",
            "tenant",
            "branch",
            "branch_name",
            "opened_by_email",
            "status",
            "opening_cash",
            "closing_cash_declared",
            "expected_cash",
            "notes",
            "opened_at",
            "closed_at",
        ]


class POSSessionOpenSerializer(serializers.Serializer):
    branch_id = serializers.UUIDField(required=False, allow_null=True)
    opening_cash = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class POSSessionCloseSerializer(serializers.Serializer):
    closing_cash_declared = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.00")
    )
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class POSSaleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = POSSaleItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "unit_price",
            "quantity",
            "line_subtotal",
        ]


class POSSaleSerializer(serializers.ModelSerializer):
    cashier_email = serializers.EmailField(source="cashier.email", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    items = POSSaleItemSerializer(many=True, read_only=True)

    class Meta:
        model = POSSale
        fields = [
            "id",
            "tenant",
            "session",
            "branch",
            "branch_name",
            "cashier_email",
            "receipt_number",
            "customer_name",
            "tender_method",
            "status",
            "currency",
            "subtotal_amount",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "amount_tendered",
            "change_due",
            "items",
            "created_at",
        ]


class POSSaleItemInputSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class POSSaleCreateSerializer(serializers.Serializer):
    session_id = serializers.UUIDField(required=False, allow_null=True)
    branch_id = serializers.UUIDField(required=False, allow_null=True)
    customer_name = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    tender_method = serializers.ChoiceField(
        choices=POSTenderMethod.choices, default=POSTenderMethod.CASH
    )
    discount_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    tax_rate_percent = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    amount_tendered = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.00"), required=False, allow_null=True
    )
    idempotency_key = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    items = POSSaleItemInputSerializer(many=True, min_length=1)
