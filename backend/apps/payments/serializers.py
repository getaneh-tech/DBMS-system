from rest_framework import serializers

from apps.payments.models import Payment, PaymentProvider


class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.EmailField(source="customer.email", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order",
            "order_number",
            "customer",
            "customer_email",
            "provider",
            "amount",
            "currency",
            "status",
            "provider_reference",
            "instructions",
            "failure_reason",
            "paid_at",
            "created_at",
            "updated_at",
        ]


class PaymentInitiateSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    provider = serializers.ChoiceField(
        choices=PaymentProvider.choices,
        default=PaymentProvider.CASH_ON_DELIVERY,
    )
    idempotency_key = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
