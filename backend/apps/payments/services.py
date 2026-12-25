"""Payment initiation, webhook verification, and settlement services."""
import secrets

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import log_event
from apps.notifications.models import NotificationType
from apps.notifications.services import schedule_notification
from apps.orders.models import Order, OrderPaymentStatus, SellerOrderStatus
from apps.orders.services import transition_seller_order_status
from apps.payments.adapters import get_payment_adapter
from apps.payments.models import (
    Payment,
    PaymentProvider,
    PaymentStatus,
    PaymentWebhookEvent,
)


@transaction.atomic
def initiate_order_payment(
    *,
    order: Order,
    customer,
    provider: str,
    idempotency_key: str = "",
) -> tuple[Payment, bool]:
    """Create a pending Payment record idempotently; never marks an order paid directly."""
    if order.customer_id != customer.id:
        raise PermissionDenied("You cannot initiate payment for another user's order.")
    if order.payment_status == OrderPaymentStatus.PAID:
        raise ValidationError({"order": "This order has already been paid."})
    if provider not in PaymentProvider.values:
        raise ValidationError({"provider": "Unsupported payment provider."})

    clean_key = (idempotency_key or "").strip() or f"pay-{order.id}-{secrets.token_hex(6)}"
    existing = Payment.objects.filter(idempotency_key=clean_key).first()
    if existing is not None:
        if existing.customer_id != customer.id or existing.order_id != order.id:
            raise ValidationError({"idempotency_key": "Idempotency key belongs to another payment."})
        return existing, False

    adapter = get_payment_adapter(provider)
    try:
        payment = Payment.objects.create(
            order=order,
            customer=customer,
            provider=provider,
            amount=order.total_amount,
            currency=order.currency,
            status=PaymentStatus.PENDING,
            idempotency_key=clean_key,
        )
    except IntegrityError:
        existing = Payment.objects.get(idempotency_key=clean_key)
        return existing, False

    details = adapter.build_initiation_details(payment=payment)
    payment.provider_reference = details.get("provider_reference", "")
    payment.instructions = details.get("instructions", "")
    payment.save(update_fields=["provider_reference", "instructions", "updated_at"])

    log_event(
        action="payment.initiated",
        resource_type="payment",
        resource_id=str(payment.id),
        actor=customer,
        metadata={
            "order_number": order.order_number,
            "provider": provider,
            "amount": str(payment.amount),
        },
    )
    return payment, True


@transaction.atomic
def _mark_payment_succeeded(payment: Payment, *, actor=None, source: str = "webhook") -> Payment:
    locked = Payment.objects.select_for_update(of=("self",)).select_related("order").get(
        id=payment.id
    )
    if locked.status == PaymentStatus.SUCCEEDED:
        return locked

    locked.status = PaymentStatus.SUCCEEDED
    locked.paid_at = timezone.now()
    locked.save(update_fields=["status", "paid_at", "updated_at"])

    order = Order.objects.select_for_update(of=("self",)).get(id=locked.order_id)
    order.payment_status = OrderPaymentStatus.PAID
    order.save(update_fields=["payment_status", "updated_at"])

    for seller_order in order.seller_orders.filter(status=SellerOrderStatus.PENDING_PAYMENT):
        transition_seller_order_status(
            seller_order=seller_order,
            new_status=SellerOrderStatus.CONFIRMED,
            actor=actor,
            reason=f"Payment verified via {source}",
            is_customer=False,
        )

    from apps.platform.services import record_commission_for_seller_order

    for seller_order in order.seller_orders.select_related("business", "tenant", "order").all():
        record_commission_for_seller_order(seller_order=seller_order, actor=actor)

    log_event(
        action="payment.succeeded",
        resource_type="payment",
        resource_id=str(locked.id),
        actor=actor,
        metadata={
            "order_number": order.order_number,
            "provider": locked.provider,
            "amount": str(locked.amount),
            "source": source,
        },
    )

    customer_id = str(order.customer_id)
    order_number = order.order_number
    order_id = str(order.id)
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=customer_id,
            notification_type=NotificationType.PAYMENT_CONFIRMED,
            title=f"Payment confirmed for {order_number}",
            body=f"Your payment of {locked.amount} {locked.currency} was verified.",
            reference_type="order",
            reference_id=order_id,
        )
    )
    return locked


def process_payment_webhook(
    *,
    provider: str,
    raw_body: bytes,
    payload: dict,
    signature_header: str,
) -> tuple[PaymentWebhookEvent, bool]:
    """Verify HMAC signature, enforce event_id idempotency, and update payment status."""
    adapter = get_payment_adapter(provider)
    event_id = str(payload.get("event_id") or "").strip()
    if not event_id:
        raise ValidationError({"event_id": "Webhook payload must include event_id."})

    existing_event = PaymentWebhookEvent.objects.filter(event_id=event_id).first()
    if existing_event is not None:
        return existing_event, False

    signature_valid = adapter.verify_webhook_signature(
        raw_body=raw_body,
        signature_header=signature_header,
    )
    if not signature_valid:
        PaymentWebhookEvent.objects.create(
            provider=provider,
            event_id=event_id,
            signature_valid=False,
            payload=payload,
        )
        raise PermissionDenied("Invalid payment webhook signature.")

    with transaction.atomic():
        provider_ref = str(payload.get("provider_reference") or "").strip()
        payment = Payment.objects.filter(provider=provider, provider_reference=provider_ref).first()
        if payment is None:
            raise ValidationError({"provider_reference": "Matching payment record not found."})

        webhook_status = str(payload.get("status") or "").lower()
        if webhook_status == PaymentStatus.SUCCEEDED:
            payment = _mark_payment_succeeded(payment, actor=None, source=f"webhook:{provider}")
        elif webhook_status == PaymentStatus.FAILED:
            payment.status = PaymentStatus.FAILED
            payment.failure_reason = str(payload.get("failure_reason") or "Payment failed")[:255]
            payment.save(update_fields=["status", "failure_reason", "updated_at"])
            order = payment.order
            order.payment_status = OrderPaymentStatus.FAILED
            order.save(update_fields=["payment_status", "updated_at"])

        event = PaymentWebhookEvent.objects.create(
            provider=provider,
            event_id=event_id,
            payment=payment,
            signature_valid=True,
            payload=payload,
            processed_at=timezone.now(),
        )
        return event, True


@transaction.atomic
def confirm_manual_payment(*, payment: Payment, actor) -> Payment:
    """Platform-admin manual settlement confirmation for COD / Bank Transfer."""
    if payment.status == PaymentStatus.FAILED:
        raise ValidationError({"status": "Cannot confirm a failed payment."})
    return _mark_payment_succeeded(payment, actor=actor, source="platform_admin")
