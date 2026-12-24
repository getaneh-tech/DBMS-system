"""Transactional purchasing, goods receipt, and supplier payment services."""
import secrets
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_event
from apps.businesses.models import Branch
from apps.inventory.services import receive_purchase_stock
from apps.products.models import Product
from apps.suppliers.models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseOrderStatus,
    PurchasePaymentStatus,
    Supplier,
)


def _gen_number(prefix: str) -> str:
    return f"{prefix}-{timezone.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"


@transaction.atomic
def create_purchase_order(
    *,
    tenant,
    supplier: Supplier,
    items_data: list[dict],
    branch: Branch | None = None,
    expected_date=None,
    notes: str = "",
    status: str = PurchaseOrderStatus.ORDERED,
    actor=None,
) -> PurchaseOrder:
    if supplier.tenant_id != tenant.id:
        raise ValidationError({"supplier": "Supplier does not belong to this tenant."})
    if branch is not None and branch.tenant_id != tenant.id:
        raise ValidationError({"branch": "Branch does not belong to this tenant."})
    if not items_data:
        raise ValidationError({"items": "At least one purchase order item is required."})

    po = PurchaseOrder.objects.create(
        tenant=tenant,
        supplier=supplier,
        branch=branch,
        po_number=_gen_number("PO"),
        status=status,
        expected_date=expected_date,
        notes=(notes or "")[:500],
        created_by=actor,
    )

    total = Decimal("0.00")
    seen_products = set()
    for row in items_data:
        product = Product.objects.filter(id=row["product_id"], tenant=tenant).first()
        if product is None:
            raise ValidationError({"items": "Product not found for this tenant."})
        if product.id in seen_products:
            raise ValidationError({"items": f"Duplicate product '{product.name}' in purchase order."})
        seen_products.add(product.id)

        qty = int(row["quantity_ordered"])
        unit_cost = Decimal(row["unit_cost"]).quantize(Decimal("0.01"))
        line_total = (unit_cost * qty).quantize(Decimal("0.01"))
        PurchaseOrderItem.objects.create(
            purchase_order=po,
            product=product,
            product_name=product.name,
            unit_cost=unit_cost,
            quantity_ordered=qty,
            line_total=line_total,
        )
        total += line_total

    po.total_amount = total.quantize(Decimal("0.01"))
    po.save(update_fields=["total_amount", "updated_at"])

    log_event(
        action="purchase_order.created",
        resource_type="purchase_order",
        resource_id=str(po.id),
        actor=actor,
        tenant=tenant,
        metadata={"po_number": po.po_number, "total_amount": str(po.total_amount)},
    )
    return po


@transaction.atomic
def receive_purchase_order_goods(
    *,
    tenant,
    purchase_order: PurchaseOrder,
    receipt_items: list[dict],
    notes: str = "",
    actor=None,
) -> GoodsReceipt:
    """Receive ordered quantities into inventory and update PO status."""
    locked_po = (
        PurchaseOrder.objects.select_for_update(of=("self",))
        .filter(id=purchase_order.id, tenant=tenant)
        .first()
    )
    if locked_po is None:
        raise ValidationError({"purchase_order": "Purchase order not found."})
    if locked_po.status in (PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.RECEIVED):
        raise ValidationError(
            {"purchase_order": f"Cannot receive goods for PO in status '{locked_po.status}'."}
        )
    if not receipt_items:
        raise ValidationError({"items": "Provide at least one received item."})

    receipt = GoodsReceipt.objects.create(
        tenant=tenant,
        purchase_order=locked_po,
        receipt_number=_gen_number("GRN"),
        received_by=actor,
        notes=(notes or "")[:500],
    )

    po_items = {
        str(item.id): item
        for item in PurchaseOrderItem.objects.select_for_update(of=("self",))
        .filter(purchase_order=locked_po)
        .select_related("product")
    }

    for entry in receipt_items:
        po_item = po_items.get(str(entry["purchase_order_item_id"]))
        if po_item is None:
            raise ValidationError({"items": "Purchase order item not found."})
        qty = int(entry["quantity_received"])
        remaining = po_item.quantity_ordered - po_item.quantity_received
        if qty <= 0 or qty > remaining:
            raise ValidationError(
                {
                    "items": (
                        f"Invalid received quantity {qty} for '{po_item.product_name}' "
                        f"(remaining: {remaining})."
                    )
                }
            )
        po_item.quantity_received += qty
        po_item.save(update_fields=["quantity_received"])
        GoodsReceiptItem.objects.create(
            receipt=receipt,
            purchase_order_item=po_item,
            quantity_received=qty,
        )
        receive_purchase_stock(
            tenant=tenant,
            product=po_item.product,
            quantity=qty,
            reference_id=receipt.receipt_number,
            branch=locked_po.branch,
            actor=actor,
        )

    all_items = list(PurchaseOrderItem.objects.filter(purchase_order=locked_po))
    if all(i.quantity_received >= i.quantity_ordered for i in all_items):
        locked_po.status = PurchaseOrderStatus.RECEIVED
    else:
        locked_po.status = PurchaseOrderStatus.PARTIALLY_RECEIVED
    locked_po.save(update_fields=["status", "updated_at"])

    log_event(
        action="purchase_order.goods_received",
        resource_type="goods_receipt",
        resource_id=str(receipt.id),
        actor=actor,
        tenant=tenant,
        metadata={"po_number": locked_po.po_number, "receipt_number": receipt.receipt_number},
    )
    return receipt


@transaction.atomic
def record_supplier_payment(
    *,
    tenant,
    purchase_order: PurchaseOrder,
    amount: Decimal,
    actor=None,
) -> PurchaseOrder:
    locked_po = (
        PurchaseOrder.objects.select_for_update(of=("self",))
        .filter(id=purchase_order.id, tenant=tenant)
        .first()
    )
    if locked_po is None:
        raise ValidationError({"purchase_order": "Purchase order not found."})
    if locked_po.status == PurchaseOrderStatus.CANCELLED:
        raise ValidationError({"purchase_order": "Cannot record payment for a cancelled PO."})
    amount = Decimal(amount).quantize(Decimal("0.01"))
    if amount <= Decimal("0.00"):
        raise ValidationError({"amount": "Payment amount must be greater than zero."})
    if locked_po.amount_paid + amount > locked_po.total_amount:
        raise ValidationError({"amount": "Payment exceeds remaining purchase order balance."})

    locked_po.amount_paid = (locked_po.amount_paid + amount).quantize(Decimal("0.01"))
    if locked_po.amount_paid >= locked_po.total_amount:
        locked_po.payment_status = PurchasePaymentStatus.PAID
    else:
        locked_po.payment_status = PurchasePaymentStatus.PARTIAL
    locked_po.save(update_fields=["amount_paid", "payment_status", "updated_at"])

    log_event(
        action="purchase_order.payment_recorded",
        resource_type="purchase_order",
        resource_id=str(locked_po.id),
        actor=actor,
        tenant=tenant,
        metadata={
            "po_number": locked_po.po_number,
            "amount": str(amount),
            "payment_status": locked_po.payment_status,
        },
    )
    return locked_po
