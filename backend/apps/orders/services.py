"""Transactional multi-vendor checkout and order lifecycle services."""
import secrets
from collections import defaultdict
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import log_event
from apps.businesses.models import Branch
from apps.cart.models import Cart, CartItem
from apps.cart.services import clear_cart
from apps.customers.models import CustomerAddress
from apps.deliveries.models import DeliveryOption, FulfillmentType
from apps.deliveries.services import create_shipment_for_seller_order
from apps.inventory.services import (
    commit_reservation,
    release_or_restore_reservation,
    reserve_stock_for_order,
)
from apps.notifications.models import NotificationType
from apps.notifications.services import schedule_notification
from apps.orders.models import (
    Order,
    OrderItem,
    OrderStatusHistory,
    ParentOrderStatus,
    SellerOrder,
    SellerOrderStatus,
)
from apps.tenants.models import BusinessMembership, MembershipStatus

ALLOWED_SELLER_TRANSITIONS: dict[str, set[str]] = {
    SellerOrderStatus.PENDING_PAYMENT: {
        SellerOrderStatus.CONFIRMED,
        SellerOrderStatus.REJECTED,
        SellerOrderStatus.CANCELLED,
    },
    SellerOrderStatus.CONFIRMED: {
        SellerOrderStatus.PROCESSING,
        SellerOrderStatus.CANCELLED,
    },
    SellerOrderStatus.PROCESSING: {
        SellerOrderStatus.READY_FOR_DISPATCH,
        SellerOrderStatus.SHIPPED,
        SellerOrderStatus.CANCELLED,
    },
    SellerOrderStatus.READY_FOR_DISPATCH: {
        SellerOrderStatus.SHIPPED,
        SellerOrderStatus.DELIVERED,
        SellerOrderStatus.CANCELLED,
    },
    SellerOrderStatus.SHIPPED: {
        SellerOrderStatus.DELIVERED,
    },
    SellerOrderStatus.DELIVERED: set(),
    SellerOrderStatus.CANCELLED: set(),
    SellerOrderStatus.REJECTED: set(),
}

CUSTOMER_CANCELLABLE_STATUSES = {
    SellerOrderStatus.PENDING_PAYMENT,
    SellerOrderStatus.CONFIRMED,
}


def _generate_order_number(prefix: str = "ORD") -> str:
    stamp = timezone.now().strftime("%Y%m%d")
    token = secrets.token_hex(3).upper()
    return f"{prefix}-{stamp}-{token}"


def _sync_parent_order_status(order: Order) -> None:
    statuses = list(order.seller_orders.values_list("status", flat=True))
    if not statuses:
        return
    if all(s in (SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED) for s in statuses):
        new_status = ParentOrderStatus.CANCELLED
    elif all(
        s in (SellerOrderStatus.DELIVERED, SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED)
        for s in statuses
    ):
        new_status = ParentOrderStatus.COMPLETED
    elif any(
        s in (
            SellerOrderStatus.CONFIRMED,
            SellerOrderStatus.PROCESSING,
            SellerOrderStatus.READY_FOR_DISPATCH,
            SellerOrderStatus.SHIPPED,
            SellerOrderStatus.DELIVERED,
        )
        for s in statuses
    ):
        new_status = ParentOrderStatus.PROCESSING
    else:
        new_status = ParentOrderStatus.PENDING_PAYMENT

    if order.status != new_status:
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])


@transaction.atomic
def create_checkout_order(
    *,
    user,
    address_id,
    idempotency_key: str = "",
    delivery_selections: dict[str, str] | None = None,
    notes: str = "",
) -> tuple[Order, bool]:
    """
    Create a multi-vendor parent Order + SellerOrders from the user's Cart.

    Returns `(order, created)`. Replaying the same `idempotency_key` returns `(existing_order, False)`.
    """
    clean_key = (idempotency_key or "").strip()
    if clean_key:
        existing = (
            Order.objects.filter(customer=user, idempotency_key=clean_key)
            .prefetch_related("seller_orders__items", "seller_orders__status_history")
            .first()
        )
        if existing is not None:
            return existing, False

    address = CustomerAddress.objects.filter(id=address_id, user=user).first()
    if address is None:
        raise ValidationError({"address_id": "Valid delivery address belonging to you is required."})

    cart = Cart.objects.select_for_update(of=("self",)).filter(user=user).first()
    if cart is None:
        raise ValidationError({"cart": "Your shopping cart is empty."})

    cart_items = list(
        CartItem.objects.filter(cart=cart)
        .select_related("product", "product__business", "tenant")
        .order_by("created_at")
    )
    if not cart_items:
        raise ValidationError({"cart": "Your shopping cart is empty."})

    shipping_snapshot = {
        "address_id": str(address.id),
        "label": address.label,
        "recipient_name": address.recipient_name,
        "phone_number": address.phone_number,
        "region": address.region,
        "city": address.city,
        "subcity": address.subcity,
        "address_line": address.address_line,
        "delivery_notes": address.delivery_notes,
    }

    try:
        order = Order.objects.create(
            order_number=_generate_order_number("ORD"),
            customer=user,
            idempotency_key=clean_key,
            status=ParentOrderStatus.PENDING_PAYMENT,
            shipping_snapshot=shipping_snapshot,
            notes=(notes or "").strip()[:500],
        )
    except IntegrityError:
        if clean_key:
            existing = Order.objects.get(customer=user, idempotency_key=clean_key)
            return existing, False
        raise

    grouped: dict = defaultdict(list)
    for item in cart_items:
        grouped[item.tenant_id].append(item)

    selections = delivery_selections or {}
    order_subtotal = Decimal("0.00")
    order_delivery_total = Decimal("0.00")
    vendor_notify_targets: list[tuple[str, str, str]] = []

    for index, (tenant_id, items) in enumerate(grouped.items(), start=1):
        first_product = items[0].product
        tenant = first_product.tenant
        business = first_product.business
        primary_branch = Branch.objects.filter(tenant=tenant, is_active=True).order_by(
            "-is_primary", "created_at"
        ).first()

        selected_option = None
        selected_option_id = selections.get(str(tenant_id))
        if selected_option_id:
            selected_option = DeliveryOption.objects.filter(
                id=selected_option_id,
                tenant=tenant,
                is_active=True,
            ).first()
            if selected_option is None:
                raise ValidationError(
                    {
                        "delivery_selections": (
                            f"Invalid delivery option '{selected_option_id}' for business '{business.business_name}'."
                        )
                    }
                )

        delivery_fee = (
            selected_option.fee.quantize(Decimal("0.01"))
            if selected_option is not None
            else Decimal("0.00")
        )
        fulfillment_type = (
            selected_option.fulfillment_type
            if selected_option is not None
            else FulfillmentType.SELLER_DELIVERY
        )

        seller_order = SellerOrder.objects.create(
            order=order,
            order_number=f"{order.order_number}-{index}",
            tenant=tenant,
            business=business,
            branch=primary_branch,
            status=SellerOrderStatus.PENDING_PAYMENT,
            fulfillment_type=fulfillment_type,
            delivery_fee=delivery_fee,
        )

        vendor_subtotal = Decimal("0.00")
        for cart_item in items:
            product = cart_item.product
            if not product.is_available_for_purchase:
                raise ValidationError(
                    {"product": f"'{product.name}' is no longer available for purchase."}
                )
            if cart_item.quantity < product.min_order_quantity:
                raise ValidationError(
                    {
                        "quantity": (
                            f"Minimum order quantity for '{product.name}' is {product.min_order_quantity}."
                        )
                    }
                )
            if product.max_order_quantity and cart_item.quantity > product.max_order_quantity:
                raise ValidationError(
                    {
                        "quantity": (
                            f"Maximum order quantity for '{product.name}' is {product.max_order_quantity}."
                        )
                    }
                )

            reservation = reserve_stock_for_order(
                product=product,
                quantity=cart_item.quantity,
                order_reference=seller_order.order_number,
                seller_order_id=seller_order.id,
                branch=primary_branch,
                actor=user,
            )

            unit_price = product.effective_price.quantize(Decimal("0.01"))
            line_subtotal = (unit_price * cart_item.quantity).quantize(Decimal("0.01"))
            OrderItem.objects.create(
                seller_order=seller_order,
                product=product,
                product_name=product.name,
                product_sku=product.sku,
                unit_price=unit_price,
                quantity=cart_item.quantity,
                line_subtotal=line_subtotal,
                reservation=reservation,
            )
            vendor_subtotal += line_subtotal

        seller_order.subtotal_amount = vendor_subtotal.quantize(Decimal("0.01"))
        seller_order.total_amount = (vendor_subtotal + delivery_fee).quantize(Decimal("0.01"))
        seller_order.save(update_fields=["subtotal_amount", "total_amount", "updated_at"])

        OrderStatusHistory.objects.create(
            seller_order=seller_order,
            previous_status="",
            new_status=SellerOrderStatus.PENDING_PAYMENT,
            actor=user,
            reason="Order placed at checkout",
        )
        create_shipment_for_seller_order(
            seller_order=seller_order,
            delivery_option=selected_option,
            delivery_fee=delivery_fee,
            fulfillment_type=fulfillment_type,
            actor=user,
        )

        order_subtotal += seller_order.subtotal_amount
        order_delivery_total += delivery_fee

        owner_membership = (
            BusinessMembership.objects.filter(
                tenant=tenant,
                status=MembershipStatus.ACTIVE,
            )
            .order_by("created_at")
            .first()
        )
        if owner_membership:
            vendor_notify_targets.append(
                (str(owner_membership.user_id), str(tenant.id), seller_order.order_number)
            )

    order.subtotal_amount = order_subtotal.quantize(Decimal("0.01"))
    order.delivery_fee_total = order_delivery_total.quantize(Decimal("0.01"))
    order.total_amount = (order_subtotal + order_delivery_total).quantize(Decimal("0.01"))
    order.save(
        update_fields=["subtotal_amount", "delivery_fee_total", "total_amount", "updated_at"]
    )

    clear_cart(cart=cart)

    log_event(
        action="order.created",
        resource_type="order",
        resource_id=str(order.id),
        actor=user,
        metadata={
            "order_number": order.order_number,
            "total_amount": str(order.total_amount),
            "vendor_count": len(grouped),
        },
    )

    customer_id = str(user.id)
    order_number = order.order_number
    order_id = str(order.id)
    total_str = f"{order.total_amount} {order.currency}"

    def _notify_after_commit():
        schedule_notification(
            user_id=customer_id,
            notification_type=NotificationType.ORDER_PLACED,
            title=f"Order {order_number} placed",
            body=f"Your order {order_number} ({total_str}) has been received.",
            reference_type="order",
            reference_id=order_id,
        )
        for target_user_id, target_tenant_id, sub_num in vendor_notify_targets:
            schedule_notification(
                user_id=target_user_id,
                tenant_id=target_tenant_id,
                notification_type=NotificationType.ORDER_PLACED,
                title=f"New vendor order {sub_num}",
                body=f"You have received a new order {sub_num}.",
                reference_type="seller_order",
                reference_id=order_id,
            )

    transaction.on_commit(_notify_after_commit)
    return order, True


@transaction.atomic
def transition_seller_order_status(
    *,
    seller_order: SellerOrder,
    new_status: str,
    actor,
    reason: str = "",
    is_customer: bool = False,
) -> SellerOrder:
    """Validate and apply a SellerOrder status transition with inventory & history sync."""
    locked = (
        SellerOrder.objects.select_for_update(of=("self",))
        .select_related("order", "tenant", "business")
        .get(id=seller_order.id)
    )
    previous_status = locked.status
    if new_status == previous_status:
        return locked

    if is_customer:
        if new_status != SellerOrderStatus.CANCELLED:
            raise PermissionDenied("Customers can only request order cancellation.")
        if previous_status not in CUSTOMER_CANCELLABLE_STATUSES:
            raise ValidationError(
                {"status": f"Order in status '{previous_status}' cannot be cancelled by customer."}
            )
    else:
        allowed = ALLOWED_SELLER_TRANSITIONS.get(previous_status, set())
        if new_status not in allowed:
            raise ValidationError(
                {
                    "status": (
                        f"Transition from '{previous_status}' to '{new_status}' is not allowed."
                    )
                }
            )

    if new_status == SellerOrderStatus.CONFIRMED:
        for item in locked.items.select_related("reservation").all():
            if item.reservation is not None:
                commit_reservation(item.reservation, actor=actor)
    elif new_status in (SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED):
        for item in locked.items.select_related("reservation").all():
            if item.reservation is not None:
                release_or_restore_reservation(
                    item.reservation,
                    reason=reason or f"Order {new_status}",
                    actor=actor,
                )
        locked.cancellation_reason = (reason or "")[:255]
        locked.cancelled_at = timezone.now()

        from apps.platform.services import reverse_commission_for_seller_order

        reverse_commission_for_seller_order(
            seller_order=locked,
            reason=locked.cancellation_reason or f"Order {new_status}",
            actor=actor,
        )

    locked.status = new_status
    locked.save(update_fields=["status", "cancellation_reason", "cancelled_at", "updated_at"])

    OrderStatusHistory.objects.create(
        seller_order=locked,
        previous_status=previous_status,
        new_status=new_status,
        actor=actor,
        reason=(reason or "")[:255],
    )
    _sync_parent_order_status(locked.order)

    log_event(
        action=f"seller_order.{new_status}",
        resource_type="seller_order",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={
            "order_number": locked.order_number,
            "previous_status": previous_status,
            "new_status": new_status,
            "reason": reason,
        },
    )

    customer_id = str(locked.order.customer_id)
    sub_number = locked.order_number
    sub_id = str(locked.id)
    notif_type = (
        NotificationType.ORDER_CANCELLED
        if new_status in (SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED)
        else NotificationType.ORDER_STATUS_CHANGED
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=customer_id,
            notification_type=notif_type,
            title=f"Order {sub_number} is now {new_status}",
            body=f"Your order {sub_number} changed from {previous_status} to {new_status}.",
            reference_type="seller_order",
            reference_id=sub_id,
        )
    )
    return locked
