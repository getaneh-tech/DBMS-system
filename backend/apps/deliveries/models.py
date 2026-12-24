"""Phase 4 DeliveryOption, Shipment, and TrackingEvent models."""
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.tenants.models import Tenant


class FulfillmentType(models.TextChoices):
    PICKUP = "pickup", "Customer Pickup"
    SELLER_DELIVERY = "seller_delivery", "Seller Managed Delivery"
    PLATFORM_DELIVERY = "platform_delivery", "Platform Delivery"


class ShipmentStatus(models.TextChoices):
    PENDING = "pending", "Pending Assignment"
    ASSIGNED = "assigned", "Assigned"
    PICKED_UP = "picked_up", "Picked Up"
    IN_TRANSIT = "in_transit", "In Transit"
    OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
    DELIVERED = "delivered", "Delivered"
    FAILED = "failed", "Delivery Failed"


class DeliveryOption(models.Model):
    """Tenant-configured delivery or pickup option offered at checkout."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="delivery_options")
    name = models.CharField(max_length=120)
    fulfillment_type = models.CharField(
        max_length=30,
        choices=FulfillmentType.choices,
        default=FulfillmentType.SELLER_DELIVERY,
    )
    fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    estimated_days_min = models.PositiveIntegerField(default=1)
    estimated_days_max = models.PositiveIntegerField(default=3)
    supported_cities = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "deliveries_option"
        ordering = ["fee", "name"]
        indexes = [
            models.Index(fields=["tenant", "is_active"], name="idx_deliv_opt_tenant_active"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.fee} ETB)"


class Shipment(models.Model):
    """Delivery tracking record 1:1 with a vendor SellerOrder."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller_order = models.OneToOneField(
        "orders.SellerOrder",
        on_delete=models.CASCADE,
        related_name="shipment",
    )
    delivery_option = models.ForeignKey(
        DeliveryOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipments",
    )
    fulfillment_type = models.CharField(
        max_length=30,
        choices=FulfillmentType.choices,
        default=FulfillmentType.SELLER_DELIVERY,
    )
    carrier_name = models.CharField(max_length=120, blank=True)
    tracking_number = models.CharField(max_length=80, blank=True, db_index=True)
    driver_name = models.CharField(max_length=120, blank=True)
    driver_phone = models.CharField(max_length=30, blank=True)
    delivery_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(
        max_length=30,
        choices=ShipmentStatus.choices,
        default=ShipmentStatus.PENDING,
        db_index=True,
    )
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "deliveries_shipment"
        ordering = ["-created_at"]


class TrackingEvent(models.Model):
    """Append-only delivery tracking timeline event."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.CASCADE,
        related_name="events",
    )
    status = models.CharField(max_length=30, choices=ShipmentStatus.choices)
    location = models.CharField(max_length=150, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tracking_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "deliveries_tracking_event"
        ordering = ["created_at"]
