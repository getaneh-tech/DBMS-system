"""Delivery & shipment management services."""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_event
from apps.deliveries.models import (
    DeliveryOption,
    FulfillmentType,
    Shipment,
    ShipmentStatus,
    TrackingEvent,
)
from apps.notifications.models import NotificationType
from apps.notifications.services import schedule_notification


@transaction.atomic
def create_shipment_for_seller_order(
    *,
    seller_order,
    delivery_option: DeliveryOption | None = None,
    delivery_fee: Decimal = Decimal("0.00"),
    fulfillment_type: str = FulfillmentType.SELLER_DELIVERY,
    actor=None,
) -> Shipment:
    shipment = Shipment.objects.create(
        seller_order=seller_order,
        delivery_option=delivery_option,
        fulfillment_type=fulfillment_type,
        delivery_fee=delivery_fee,
        status=ShipmentStatus.PENDING,
    )
    TrackingEvent.objects.create(
        shipment=shipment,
        status=ShipmentStatus.PENDING,
        notes="Shipment created awaiting vendor dispatch.",
        actor=actor,
    )
    return shipment


@transaction.atomic
def update_shipment_tracking(
    *,
    shipment: Shipment,
    status: str | None = None,
    carrier_name: str | None = None,
    tracking_number: str | None = None,
    driver_name: str | None = None,
    driver_phone: str | None = None,
    location: str = "",
    notes: str = "",
    actor=None,
) -> Shipment:
    locked = Shipment.objects.select_for_update(of=("self",)).select_related(
        "seller_order__order", "seller_order__tenant"
    ).get(id=shipment.id)

    if carrier_name is not None:
        locked.carrier_name = carrier_name
    if tracking_number is not None:
        locked.tracking_number = tracking_number
    if driver_name is not None:
        locked.driver_name = driver_name
    if driver_phone is not None:
        locked.driver_phone = driver_phone

    if status is not None:
        if status not in ShipmentStatus.values:
            raise ValidationError({"status": "Invalid shipment status."})
        locked.status = status
        if status == ShipmentStatus.DELIVERED and locked.delivered_at is None:
            locked.delivered_at = timezone.now()

    locked.save()
    TrackingEvent.objects.create(
        shipment=locked,
        status=locked.status,
        location=location[:150],
        notes=(notes or f"Shipment updated to {locked.status}")[:255],
        actor=actor,
    )

    log_event(
        action="delivery.updated",
        resource_type="shipment",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.seller_order.tenant,
        metadata={
            "seller_order_number": locked.seller_order.order_number,
            "status": locked.status,
            "tracking_number": locked.tracking_number,
        },
    )

    customer_id = locked.seller_order.order.customer_id
    seller_order_number = locked.seller_order.order_number
    shipment_status = locked.status
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=customer_id,
            notification_type=NotificationType.DELIVERY_UPDATED,
            title=f"Delivery update for {seller_order_number}",
            body=f"Your shipment status is now: {shipment_status}.",
            reference_type="seller_order",
            reference_id=str(locked.seller_order_id),
            send_email=False,
        )
    )
    return locked
