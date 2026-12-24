"""Inventory serializers."""
from rest_framework import serializers

from apps.inventory.models import StockBalance, StockMovement, StockMovementType


class StockBalanceSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    available_quantity = serializers.IntegerField(read_only=True)
    is_low_stock = serializers.SerializerMethodField()

    class Meta:
        model = StockBalance
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "branch",
            "branch_name",
            "quantity_on_hand",
            "reserved_quantity",
            "available_quantity",
            "low_stock_threshold",
            "is_low_stock",
            "updated_at",
        ]

    def get_is_low_stock(self, obj: StockBalance) -> bool:
        return obj.available_quantity <= obj.low_stock_threshold


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "product",
            "product_name",
            "branch",
            "branch_name",
            "movement_type",
            "quantity_delta",
            "balance_after",
            "reference_type",
            "reference_id",
            "reason",
            "actor_email",
            "created_at",
        ]


class StockAdjustSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    branch_id = serializers.UUIDField(required=False, allow_null=True)
    quantity_delta = serializers.IntegerField()
    movement_type = serializers.ChoiceField(
        choices=[StockMovementType.RESTOCK, StockMovementType.ADJUSTMENT],
        default=StockMovementType.ADJUSTMENT,
    )
    low_stock_threshold = serializers.IntegerField(required=False, min_value=0, allow_null=True)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate_quantity_delta(self, value: int) -> int:
        if value == 0:
            raise serializers.ValidationError("Quantity delta cannot be zero.")
        return value
