from rest_framework import serializers

from apps.returns.models import Refund, ReturnReason, ReturnRequest


class RefundSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    return_reference = serializers.CharField(
        source="return_request.reference_number", read_only=True
    )

    class Meta:
        model = Refund
        fields = [
            "id",
            "reference_number",
            "return_request",
            "return_reference",
            "order",
            "payment",
            "customer_email",
            "amount",
            "currency",
            "status",
            "provider_reference",
            "notes",
            "processed_at",
            "created_at",
        ]


class ReturnRequestSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="order_item.product_name", read_only=True)
    seller_order_number = serializers.CharField(
        source="seller_order.order_number", read_only=True
    )
    business_name = serializers.CharField(
        source="seller_order.business.display_name", read_only=True
    )
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    refund = RefundSerializer(read_only=True)

    class Meta:
        model = ReturnRequest
        fields = [
            "id",
            "reference_number",
            "customer_email",
            "tenant",
            "seller_order",
            "seller_order_number",
            "business_name",
            "order_item",
            "product_name",
            "quantity",
            "reason",
            "description",
            "status",
            "seller_notes",
            "inventory_restored",
            "refund",
            "reviewed_at",
            "received_at",
            "created_at",
            "updated_at",
        ]


class ReturnRequestCreateSerializer(serializers.Serializer):
    order_item_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.ChoiceField(choices=ReturnReason.choices)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")


class ReturnReviewSerializer(serializers.Serializer):
    approve = serializers.BooleanField()
    seller_notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class ReturnReceiveSerializer(serializers.Serializer):
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class RefundProcessSerializer(serializers.Serializer):
    complete = serializers.BooleanField()
    provider_reference = serializers.CharField(
        max_length=120, required=False, allow_blank=True, default=""
    )
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
