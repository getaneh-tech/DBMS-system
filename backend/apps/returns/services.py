"""Transactional return lifecycle, inventory restoration, and idempotent refund services."""
import secrets
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import log_event
from apps.inventory.models import StockMovementType
from apps.inventory.services import adjust_stock
from apps.notifications.models import NotificationType
from apps.notifications.services import schedule_notification
from apps.orders.models import OrderItem, SellerOrderStatus
from apps.payments.models import Payment, PaymentStatus
from apps.returns.models import Refund, RefundStatus, ReturnRequest, ReturnStatus


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{timezone.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"


@transaction.atomic
def create_return_request(
    *,
    customer,
    order_item: OrderItem,
    quantity: int,
    reason: str,
    description: str = "",
) -> ReturnRequest:
    """Validate customer ownership, delivered status, and remaining returnable quantity."""
    locked_item = (
        OrderItem.objects.select_related(
            "seller_order", "seller_order__order", "seller_order__tenant", "product"
        )
        .get(id=order_item.id)
    )
    seller_order = locked_item.seller_order
    if seller_order.order.customer_id != customer.id:
        raise PermissionDenied("You can only request returns for your own orders.")
    if seller_order.status != SellerOrderStatus.DELIVERED:
        raise ValidationError(
            {"seller_order": "Returns can only be requested for delivered orders."}
        )
    if quantity <= 0:
        raise ValidationError({"quantity": "Return quantity must be at least 1."})

    already_requested = (
        ReturnRequest.objects.filter(order_item=locked_item)
        .exclude(status__in=[ReturnStatus.REJECTED, ReturnStatus.REFUND_REJECTED])
        .aggregate(total=Sum("quantity"))["total"]
        or 0
    )
    if already_requested + quantity > locked_item.quantity:
        raise ValidationError(
            {
                "quantity": (
                    f"Return quantity exceeds purchased quantity "
                    f"(remaining returnable: {max(0, locked_item.quantity - already_requested)})."
                )
            }
        )

    ret = ReturnRequest.objects.create(
        reference_number=_gen_ref("RET"),
        customer=customer,
        tenant=seller_order.tenant,
        seller_order=seller_order,
        order_item=locked_item,
        quantity=quantity,
        reason=reason,
        description=(description or "").strip(),
        status=ReturnStatus.REQUESTED,
    )
    log_event(
        action="return.requested",
        resource_type="return_request",
        resource_id=str(ret.id),
        actor=customer,
        tenant=seller_order.tenant,
        metadata={"reference_number": ret.reference_number, "quantity": quantity},
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=customer.id,
            notification_type=NotificationType.RETURN_UPDATED,
            title=f"Return {ret.reference_number} requested",
            body=f"Your return request for {locked_item.product_name} has been submitted.",
            reference_type="return_request",
            reference_id=str(ret.id),
            dedupe_key=f"ret-requested-{ret.id}",
            send_email=False,
        )
    )
    return ret


@transaction.atomic
def seller_review_return(
    *,
    return_request: ReturnRequest,
    approve: bool,
    seller_notes: str,
    actor,
) -> ReturnRequest:
    locked = (
        ReturnRequest.objects.select_for_update(of=("self",))
        .select_related("order_item")
        .get(id=return_request.id)
    )
    if locked.status != ReturnStatus.REQUESTED:
        raise ValidationError(
            {"status": f"Return in status '{locked.status}' cannot be reviewed."}
        )
    locked.status = ReturnStatus.APPROVED if approve else ReturnStatus.REJECTED
    locked.seller_notes = (seller_notes or "")[:500]
    locked.reviewed_by = actor
    locked.reviewed_at = timezone.now()
    locked.save(
        update_fields=["status", "seller_notes", "reviewed_by", "reviewed_at", "updated_at"]
    )
    log_event(
        action=f"return.{locked.status}",
        resource_type="return_request",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={"reference_number": locked.reference_number},
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=locked.customer_id,
            notification_type=NotificationType.RETURN_UPDATED,
            title=f"Return {locked.reference_number} {locked.status}",
            body=f"Your return request status is now {locked.status}.",
            reference_type="return_request",
            reference_id=str(locked.id),
            dedupe_key=f"ret-review-{locked.id}-{locked.status}",
            send_email=False,
        )
    )
    return locked


@transaction.atomic
def mark_return_goods_received(
    *,
    return_request: ReturnRequest,
    actor,
    notes: str = "",
) -> tuple[ReturnRequest, Refund]:
    """
    Mark returned goods received back, restore inventory once, and create a pending Refund.
    """
    locked = (
        ReturnRequest.objects.select_for_update(of=("self",))
        .select_related("order_item__product", "seller_order__order", "seller_order__branch")
        .get(id=return_request.id)
    )
    if locked.status != ReturnStatus.APPROVED:
        raise ValidationError({"status": "Only approved returns can be marked goods received."})

    if not locked.inventory_restored:
        if locked.order_item.product.is_tracked:
            adjust_stock(
                tenant=locked.tenant,
                product=locked.order_item.product,
                quantity_delta=locked.quantity,
                movement_type=StockMovementType.CANCELLATION_RESTORE,
                reason=f"Return goods received ({locked.reference_number})",
                branch=locked.seller_order.branch,
                actor=actor,
            )
        locked.inventory_restored = True

    locked.status = ReturnStatus.REFUND_PENDING
    locked.received_at = timezone.now()
    if notes:
        locked.seller_notes = notes[:500]
    locked.save(
        update_fields=["inventory_restored", "status", "received_at", "seller_notes", "updated_at"]
    )

    refund_amount = (locked.order_item.unit_price * locked.quantity).quantize(Decimal("0.01"))
    paid_payment = Payment.objects.filter(
        order=locked.seller_order.order, status=PaymentStatus.SUCCEEDED
    ).first()
    idemp_key = f"refund-ret-{locked.id}"

    try:
        refund = Refund.objects.create(
            reference_number=_gen_ref("RFD"),
            return_request=locked,
            order=locked.seller_order.order,
            payment=paid_payment,
            customer=locked.customer,
            amount=refund_amount,
            currency=locked.seller_order.order.currency,
            status=RefundStatus.PENDING,
            idempotency_key=idemp_key,
        )
    except IntegrityError:
        refund = Refund.objects.get(return_request=locked)

    log_event(
        action="return.goods_received",
        resource_type="return_request",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={
            "reference_number": locked.reference_number,
            "refund_reference": refund.reference_number,
            "amount": str(refund.amount),
        },
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=locked.customer_id,
            notification_type=NotificationType.REFUND_UPDATED,
            title=f"Refund {refund.reference_number} pending",
            body=f"Returned goods received for {locked.reference_number}. Refund of {refund.amount} {refund.currency} is pending.",
            reference_type="refund",
            reference_id=str(refund.id),
            dedupe_key=f"ret-refund-pending-{locked.id}",
            send_email=False,
        )
    )
    return locked, refund


@transaction.atomic
def process_refund(
    *,
    refund: Refund,
    complete: bool,
    provider_reference: str,
    notes: str,
    actor,
) -> Refund:
    """Authorized admin/finance completion or rejection of a pending Refund."""
    locked = (
        Refund.objects.select_for_update(of=("self",))
        .select_related("return_request")
        .get(id=refund.id)
    )
    if locked.status != RefundStatus.PENDING:
        raise ValidationError({"status": f"Refund is already finalized ({locked.status})."})

    locked.status = RefundStatus.COMPLETED if complete else RefundStatus.REJECTED
    locked.provider_reference = (provider_reference or "")[:120]
    locked.notes = (notes or "")[:500]
    locked.processed_by = actor
    locked.processed_at = timezone.now()
    locked.save()

    ret = locked.return_request
    ret.status = ReturnStatus.REFUND_COMPLETED if complete else ReturnStatus.REFUND_REJECTED
    ret.save(update_fields=["status", "updated_at"])

    if complete:
        from apps.platform.services import reverse_commission_for_seller_order

        reverse_commission_for_seller_order(
            seller_order=ret.seller_order,
            reason=f"Refund completed ({locked.reference_number})",
            actor=actor,
        )

    log_event(
        action=f"refund.{locked.status}",
        resource_type="refund",
        resource_id=str(locked.id),
        actor=actor,
        tenant=ret.tenant,
        metadata={
            "reference_number": locked.reference_number,
            "amount": str(locked.amount),
            "status": locked.status,
        },
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=locked.customer_id,
            notification_type=NotificationType.REFUND_UPDATED,
            title=f"Refund {locked.reference_number} {locked.status}",
            body=f"Your refund of {locked.amount} {locked.currency} is {locked.status}.",
            reference_type="refund",
            reference_id=str(locked.id),
            dedupe_key=f"refund-final-{locked.id}-{locked.status}",
            send_email=False,
        )
    )
    return locked
