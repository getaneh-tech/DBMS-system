"""Transactional inventory services with row-level locking to prevent overselling."""
from datetime import timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_event
from apps.businesses.models import Branch
from apps.inventory.models import (
    ReservationStatus,
    StockBalance,
    StockMovement,
    StockMovementType,
    StockReservation,
)
from apps.products.models import Product


def _lock_default_or_branch_balance(product: Product, branch: Branch | None = None) -> StockBalance:
    """Acquire a locked StockBalance row, bootstrapping from Product.stock_quantity if absent."""
    qs = StockBalance.objects.select_for_update(of=("self",)).filter(product=product)
    if branch is not None:
        balance = qs.filter(branch=branch).first()
    else:
        balance = qs.filter(branch__isnull=True).first()
        if balance is None:
            balance = qs.order_by("updated_at").first()

    if balance is None:
        initial_qty = product.stock_quantity if not StockBalance.objects.filter(product=product).exists() else 0
        balance = StockBalance.objects.create(
            tenant=product.tenant,
            product=product,
            branch=branch,
            quantity_on_hand=initial_qty,
            reserved_quantity=0,
        )
        balance = StockBalance.objects.select_for_update(of=("self",)).get(id=balance.id)
    return balance


def sync_product_stock_from_balances(product: Product) -> int:
    """Synchronize Product.stock_quantity with total available stock across balances."""
    if not product.is_tracked:
        return product.stock_quantity

    totals = StockBalance.objects.filter(product=product).aggregate(
        on_hand=Sum("quantity_on_hand"),
        reserved=Sum("reserved_quantity"),
    )
    on_hand = totals.get("on_hand") or 0
    reserved = totals.get("reserved") or 0
    available = max(0, on_hand - reserved)
    if product.stock_quantity != available:
        product.stock_quantity = available
        product.save(update_fields=["stock_quantity", "updated_at"])
    return available


@transaction.atomic
def reserve_stock_for_order(
    *,
    product: Product,
    quantity: int,
    order_reference: str,
    seller_order_id=None,
    branch: Branch | None = None,
    actor=None,
    ttl_minutes: int = 30,
) -> StockReservation | None:
    """Atomically reserve stock for an order item, preventing concurrent overselling."""
    if quantity <= 0:
        raise ValidationError({"quantity": "Quantity must be at least 1."})

    locked_product = Product.objects.select_for_update(of=("self",)).get(id=product.id)
    if not locked_product.is_tracked:
        return None

    balance = _lock_default_or_branch_balance(locked_product, branch=branch)
    if balance.available_quantity < quantity:
        raise ValidationError(
            {
                "stock": (
                    f"Insufficient stock for '{locked_product.name}'. "
                    f"Available: {balance.available_quantity}, requested: {quantity}."
                )
            }
        )

    balance.reserved_quantity += quantity
    balance.save(update_fields=["reserved_quantity", "updated_at"])

    reservation = StockReservation.objects.create(
        tenant=locked_product.tenant,
        product=locked_product,
        branch=balance.branch,
        order_reference=order_reference,
        seller_order_id=seller_order_id,
        quantity=quantity,
        status=ReservationStatus.ACTIVE,
        expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
    )

    available_after = sync_product_stock_from_balances(locked_product)
    StockMovement.objects.create(
        tenant=locked_product.tenant,
        product=locked_product,
        branch=balance.branch,
        movement_type=StockMovementType.RESERVATION,
        quantity_delta=-quantity,
        balance_after=available_after,
        reference_type="seller_order",
        reference_id=str(seller_order_id or order_reference),
        reason=f"Reserved for order {order_reference}",
        actor=actor,
    )
    return reservation


@transaction.atomic
def commit_reservation(reservation: StockReservation, *, actor=None) -> StockReservation:
    """Convert an active reservation into a committed stock deduction."""
    locked = StockReservation.objects.select_for_update(of=("self",)).get(id=reservation.id)
    if locked.status == ReservationStatus.COMMITTED:
        return locked
    if locked.status != ReservationStatus.ACTIVE:
        raise ValidationError({"reservation": "Only active reservations can be committed."})

    balance = _lock_default_or_branch_balance(locked.product, branch=locked.branch)
    deduct_reserved = min(balance.reserved_quantity, locked.quantity)
    balance.reserved_quantity -= deduct_reserved
    balance.quantity_on_hand = max(0, balance.quantity_on_hand - locked.quantity)
    balance.save(update_fields=["reserved_quantity", "quantity_on_hand", "updated_at"])

    locked.status = ReservationStatus.COMMITTED
    locked.save(update_fields=["status", "updated_at"])

    available_after = sync_product_stock_from_balances(locked.product)
    StockMovement.objects.create(
        tenant=locked.tenant,
        product=locked.product,
        branch=balance.branch,
        movement_type=StockMovementType.SALE,
        quantity_delta=-locked.quantity,
        balance_after=available_after,
        reference_type="seller_order",
        reference_id=str(locked.seller_order_id or locked.order_reference),
        reason=f"Committed sale for order {locked.order_reference}",
        actor=actor,
    )
    return locked


@transaction.atomic
def release_or_restore_reservation(
    reservation: StockReservation,
    *,
    reason: str = "Order cancelled",
    actor=None,
) -> StockReservation:
    """Idempotently release an active reservation or restore committed stock on cancellation."""
    locked = StockReservation.objects.select_for_update(of=("self",)).get(id=reservation.id)
    if locked.status in (ReservationStatus.RELEASED, ReservationStatus.EXPIRED):
        return locked

    balance = _lock_default_or_branch_balance(locked.product, branch=locked.branch)
    if locked.status == ReservationStatus.ACTIVE:
        balance.reserved_quantity = max(0, balance.reserved_quantity - locked.quantity)
        balance.save(update_fields=["reserved_quantity", "updated_at"])
        movement_type = StockMovementType.RELEASE
    elif locked.status == ReservationStatus.COMMITTED:
        balance.quantity_on_hand += locked.quantity
        balance.save(update_fields=["quantity_on_hand", "updated_at"])
        movement_type = StockMovementType.CANCELLATION_RESTORE
    else:
        return locked

    locked.status = ReservationStatus.RELEASED
    locked.save(update_fields=["status", "updated_at"])

    available_after = sync_product_stock_from_balances(locked.product)
    StockMovement.objects.create(
        tenant=locked.tenant,
        product=locked.product,
        branch=balance.branch,
        movement_type=movement_type,
        quantity_delta=locked.quantity,
        balance_after=available_after,
        reference_type="seller_order",
        reference_id=str(locked.seller_order_id or locked.order_reference),
        reason=reason[:255],
        actor=actor,
    )
    return locked


@transaction.atomic
def adjust_stock(
    *,
    tenant,
    product: Product,
    quantity_delta: int,
    movement_type: str = StockMovementType.ADJUSTMENT,
    reason: str = "",
    branch: Branch | None = None,
    low_stock_threshold: int | None = None,
    actor=None,
) -> StockBalance:
    """Adjust stock quantity on hand for a tenant's product/branch with audit logging."""
    if product.tenant_id != tenant.id:
        raise ValidationError({"product": "Product does not belong to this tenant."})
    if branch is not None and branch.tenant_id != tenant.id:
        raise ValidationError({"branch": "Branch does not belong to this tenant."})

    locked_product = Product.objects.select_for_update(of=("self",)).get(id=product.id)
    balance = _lock_default_or_branch_balance(locked_product, branch=branch)

    new_on_hand = balance.quantity_on_hand + quantity_delta
    if new_on_hand < balance.reserved_quantity:
        raise ValidationError(
            {
                "quantity_delta": (
                    f"Cannot reduce on-hand stock below reserved quantity ({balance.reserved_quantity})."
                )
            }
        )

    balance.quantity_on_hand = new_on_hand
    if low_stock_threshold is not None:
        balance.low_stock_threshold = max(0, low_stock_threshold)
    balance.save(update_fields=["quantity_on_hand", "low_stock_threshold", "updated_at"])

    available_after = sync_product_stock_from_balances(locked_product)
    StockMovement.objects.create(
        tenant=tenant,
        product=locked_product,
        branch=balance.branch,
        movement_type=movement_type,
        quantity_delta=quantity_delta,
        balance_after=available_after,
        reference_type="manual_adjustment",
        reference_id=str(balance.id),
        reason=reason[:255],
        actor=actor,
    )
    log_event(
        action="inventory.adjusted",
        resource_type="stock_balance",
        resource_id=str(balance.id),
        actor=actor,
        tenant=tenant,
        metadata={
            "product_id": str(locked_product.id),
            "quantity_delta": quantity_delta,
            "quantity_on_hand": balance.quantity_on_hand,
            "available_quantity": available_after,
            "reason": reason,
        },
    )
    return balance


@transaction.atomic
def deduct_pos_stock(
    *,
    tenant,
    product: Product,
    quantity: int,
    reference_id: str,
    branch: Branch | None = None,
    actor=None,
) -> None:
    """Atomically deduct stock for an in-store POS sale using row-level locking."""
    if quantity <= 0:
        raise ValidationError({"quantity": "Quantity must be at least 1."})
    if product.tenant_id != tenant.id:
        raise ValidationError({"product": "Product does not belong to this tenant."})

    locked_product = Product.objects.select_for_update(of=("self",)).get(id=product.id)
    if not locked_product.is_tracked:
        return

    balance = _lock_default_or_branch_balance(locked_product, branch=branch)
    if balance.available_quantity < quantity:
        raise ValidationError(
            {
                "stock": (
                    f"Insufficient available stock for '{locked_product.name}'. "
                    f"Available: {balance.available_quantity}, requested: {quantity}."
                )
            }
        )

    balance.quantity_on_hand -= quantity
    balance.save(update_fields=["quantity_on_hand", "updated_at"])

    available_after = sync_product_stock_from_balances(locked_product)
    StockMovement.objects.create(
        tenant=tenant,
        product=locked_product,
        branch=balance.branch,
        movement_type=StockMovementType.SALE,
        quantity_delta=-quantity,
        balance_after=available_after,
        reference_type="pos_sale",
        reference_id=str(reference_id),
        reason=f"POS sale {reference_id}",
        actor=actor,
    )


@transaction.atomic
def receive_purchase_stock(
    *,
    tenant,
    product: Product,
    quantity: int,
    reference_id: str,
    branch: Branch | None = None,
    actor=None,
) -> None:
    """Atomically add received purchase order goods into stock."""
    if quantity <= 0:
        raise ValidationError({"quantity": "Received quantity must be at least 1."})
    if product.tenant_id != tenant.id:
        raise ValidationError({"product": "Product does not belong to this tenant."})

    locked_product = Product.objects.select_for_update(of=("self",)).get(id=product.id)
    balance = _lock_default_or_branch_balance(locked_product, branch=branch)
    balance.quantity_on_hand += quantity
    balance.save(update_fields=["quantity_on_hand", "updated_at"])

    available_after = sync_product_stock_from_balances(locked_product)
    StockMovement.objects.create(
        tenant=tenant,
        product=locked_product,
        branch=balance.branch,
        movement_type=StockMovementType.RESTOCK,
        quantity_delta=quantity,
        balance_after=available_after,
        reference_type="goods_receipt",
        reference_id=str(reference_id),
        reason=f"Goods received {reference_id}",
        actor=actor,
    )
