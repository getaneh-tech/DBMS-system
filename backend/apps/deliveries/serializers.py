from rest_framework import serializers

from apps.deliveries.models import DeliveryOption, Shipment, ShipmentStatus, TrackingEvent


class DeliveryOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryOption
        fields = [
            "id",
            "tenant",
            "name",
            "fulfillment_type",
            "fee",
            "estimated_days_min",
            "estimated_days_max",
            "supported_cities",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "created_at", "updated_at"]

    def validate(self, attrs):
        min_d = attrs.get("estimated_days_min", getattr(self.instance, "estimated_days_min", 1))
        max_d = attrs.get("estimated_days_max", getattr(self.instance, "estimated_days_max", 3))
        if min_d > max_d:
            raise serializers.ValidationError(
                {"estimated_days_max": "Max estimated days must be >= min estimated days."}
            )
        return attrs


class TrackingEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrackingEvent
        fields = ["id", "status", "location", "notes", "created_at"]


class ShipmentSerializer(serializers.ModelSerializer):
    events = TrackingEventSerializer(many=True, read_only=True)
    delivery_option_name = serializers.CharField(
        source="delivery_option.name", read_only=True, default=None
    )

    class Meta:
        model = Shipment
        fields = [
            "id",
            "seller_order",
            "delivery_option",
            "delivery_option_name",
            "fulfillment_type",
            "carrier_name",
            "tracking_number",
            "driver_name",
            "driver_phone",
            "delivery_fee",
            "status",
            "delivered_at",
            "events",
            "created_at",
            "updated_at",
        ]


class ShipmentUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ShipmentStatus.choices, required=False)
    carrier_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    tracking_number = serializers.CharField(max_length=80, required=False, allow_blank=True)
    driver_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    driver_phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    location = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    notes = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
