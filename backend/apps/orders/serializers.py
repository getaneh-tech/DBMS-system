"""Order serializers for checkout, customer order history, business workspace, and platform admin."""
from rest_framework import serializers

from apps.deliveries.serializers import ShipmentSerializer
from apps.orders.models import (
    Order,
    OrderItem,
    OrderStatusHistory,
    SellerOrder,
    SellerOrderStatus,
)


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "unit_price",
            "quantity",
            "line_subtotal",
        ]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = OrderStatusHistory
        fields = [
            "id",
            "previous_status",
            "new_status",
            "actor_email",
            "reason",
            "created_at",
        ]


class SellerOrderSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source="business.business_name", read_only=True)
    parent_order_number = serializers.CharField(source="order.order_number", read_only=True)
    parent_payment_status = serializers.CharField(source="order.payment_status", read_only=True)
    customer_email = serializers.EmailField(source="order.customer.email", read_only=True)
    shipping_snapshot = serializers.JSONField(source="order.shipping_snapshot", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    shipment = ShipmentSerializer(read_only=True)

    class Meta:
        model = SellerOrder
        fields = [
            "id",
            "order",
            "parent_order_number",
            "parent_payment_status",
            "order_number",
            "tenant",
            "business",
            "business_name",
            "branch",
            "customer_email",
            "shipping_snapshot",
            "status",
            "fulfillment_type",
            "subtotal_amount",
            "delivery_fee",
            "total_amount",
            "cancellation_reason",
            "cancelled_at",
            "items",
            "status_history",
            "shipment",
            "created_at",
            "updated_at",
        ]


class OrderSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    seller_orders = SellerOrderSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "customer",
            "customer_email",
            "status",
            "payment_status",
            "currency",
            "subtotal_amount",
            "delivery_fee_total",
            "total_amount",
            "shipping_snapshot",
            "notes",
            "seller_orders",
            "created_at",
            "updated_at",
        ]


class CheckoutRequestSerializer(serializers.Serializer):
    address_id = serializers.UUIDField()
    idempotency_key = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    delivery_selections = serializers.DictField(
        child=serializers.UUIDField(),
        required=False,
        default=dict,
    )
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class SellerOrderTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SellerOrderStatus.choices)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class CustomerCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
