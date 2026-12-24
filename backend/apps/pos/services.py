"""Transactional POS session and sale checkout services."""
import secrets
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_event
from apps.businesses.models import Branch
from apps.inventory.services import deduct_pos_stock
from apps.pos.models import (
    POSSale,
    POSSaleItem,
    POSSaleStatus,
    POSSession,
    POSSessionStatus,
    POSTenderMethod,
)
from apps.products.models import Product


def _gen_receipt_number() -> str:
    return f"POS-{timezone.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"


@transaction.atomic
def open_pos_session(
    *,
    tenant,
    cashier,
    opening_cash: Decimal = Decimal("0.00"),
    branch: Branch | None = None,
    notes: str = "",
) -> POSSession:
    if branch is not None and branch.tenant_id != tenant.id:
        raise ValidationError({"branch": "Branch does not belong to this tenant."})

    existing_open = POSSession.objects.filter(
        tenant=tenant, opened_by=cashier, status=POSSessionStatus.OPEN
    ).first()
    if existing_open is not None:
        raise ValidationError({"session": "You already have an open POS session."})

    session = POSSession.objects.create(
        tenant=tenant,
        branch=branch,
        opened_by=cashier,
        opening_cash=Decimal(opening_cash).quantize(Decimal("0.01")),
        expected_cash=Decimal(opening_cash).quantize(Decimal("0.01")),
        notes=(notes or "")[:500],
    )
    log_event(
        action="pos.session_opened",
        resource_type="pos_session",
        resource_id=str(session.id),
        actor=cashier,
        tenant=tenant,
        metadata={"opening_cash": str(session.opening_cash)},
    )
    return session


@transaction.atomic
def close_pos_session(
    *,
    tenant,
    session: POSSession,
    closing_cash_declared: Decimal,
    actor,
    notes: str = "",
) -> POSSession:
    locked = (
        POSSession.objects.select_for_update(of=("self",))
        .filter(id=session.id, tenant=tenant)
        .first()
    )
    if locked is None:
        raise ValidationError({"session": "POS session not found."})
    if locked.status == POSSessionStatus.CLOSED:
        raise ValidationError({"session": "POS session is already closed."})

    cash_sales_total = (
        POSSale.objects.filter(
            session=locked,
            status=POSSaleStatus.COMPLETED,
            tender_method=POSTenderMethod.CASH,
        ).aggregate(total=Sum("total_amount"))["total"]
        or Decimal("0.00")
    )
    locked.expected_cash = (locked.opening_cash + cash_sales_total).quantize(Decimal("0.01"))
    locked.closing_cash_declared = Decimal(closing_cash_declared).quantize(Decimal("0.01"))
    locked.status = POSSessionStatus.CLOSED
    locked.closed_by = actor
    locked.closed_at = timezone.now()
    if notes:
        locked.notes = notes[:500]
    locked.save()

    log_event(
        action="pos.session_closed",
        resource_type="pos_session",
        resource_id=str(locked.id),
        actor=actor,
        tenant=tenant,
        metadata={
            "expected_cash": str(locked.expected_cash),
            "closing_cash_declared": str(locked.closing_cash_declared),
        },
    )
    return locked


@transaction.atomic
def create_pos_sale(
    *,
    tenant,
    cashier,
    items_data: list[dict],
    tender_method: str = POSTenderMethod.CASH,
    discount_amount: Decimal = Decimal("0.00"),
    tax_rate_percent: Decimal = Decimal("0.00"),
    amount_tendered: Decimal | None = None,
    session: POSSession | None = None,
    branch: Branch | None = None,
    customer_name: str = "",
    idempotency_key: str = "",
) -> tuple[POSSale, bool]:
    clean_key = (idempotency_key or "").strip()
    if clean_key:
        existing = POSSale.objects.filter(tenant=tenant, idempotency_key=clean_key).first()
        if existing is not None:
            return existing, False

    if not items_data:
        raise ValidationError({"items": "At least one product item is required."})
    if session is not None:
        if session.tenant_id != tenant.id or session.status != POSSessionStatus.OPEN:
            raise ValidationError({"session": "POS session must be open and belong to this tenant."})
        if branch is None:
            branch = session.branch
    if branch is not None and branch.tenant_id != tenant.id:
        raise ValidationError({"branch": "Branch does not belong to this tenant."})

    receipt_number = _gen_receipt_number()
    try:
        sale = POSSale.objects.create(
            tenant=tenant,
            session=session,
            branch=branch,
            cashier=cashier,
            receipt_number=receipt_number,
            idempotency_key=clean_key,
            customer_name=(customer_name or "")[:120],
            tender_method=tender_method,
            status=POSSaleStatus.COMPLETED,
        )
    except IntegrityError:
        if clean_key:
            return POSSale.objects.get(tenant=tenant, idempotency_key=clean_key), False
        raise

    subtotal = Decimal("0.00")
    for row in items_data:
        product = Product.objects.filter(id=row["product_id"], tenant=tenant).first()
        if product is None:
            raise ValidationError({"items": "Product not found for this tenant."})
        qty = int(row["quantity"])
        if qty <= 0:
            raise ValidationError({"items": "Quantity must be at least 1."})

        deduct_pos_stock(
            tenant=tenant,
            product=product,
            quantity=qty,
            reference_id=receipt_number,
            branch=branch,
            actor=cashier,
        )
        unit_price = product.effective_price.quantize(Decimal("0.01"))
        line_subtotal = (unit_price * qty).quantize(Decimal("0.01"))
        POSSaleItem.objects.create(
            sale=sale,
            product=product,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=unit_price,
            quantity=qty,
            line_subtotal=line_subtotal,
        )
        subtotal += line_subtotal

    discount = Decimal(discount_amount).quantize(Decimal("0.01"))
    if discount < Decimal("0.00") or discount > subtotal:
        raise ValidationError({"discount_amount": "Discount must be between 0 and subtotal."})

    taxable = (subtotal - discount).quantize(Decimal("0.01"))
    tax = (taxable * (Decimal(tax_rate_percent) / Decimal("100"))).quantize(Decimal("0.01"))
    total = (taxable + tax).quantize(Decimal("0.01"))

    tendered = (
        Decimal(amount_tendered).quantize(Decimal("0.01"))
        if amount_tendered is not None
        else total
    )
    if tendered < total:
        raise ValidationError({"amount_tendered": "Amount tendered cannot be less than total."})
    change = (tendered - total).quantize(Decimal("0.01"))

    sale.subtotal_amount = subtotal
    sale.discount_amount = discount
    sale.tax_amount = tax
    sale.total_amount = total
    sale.amount_tendered = tendered
    sale.change_due = change
    sale.save()

    if session is not None and tender_method == POSTenderMethod.CASH:
        session.expected_cash = (session.expected_cash + total).quantize(Decimal("0.01"))
        session.save(update_fields=["expected_cash"])

    log_event(
        action="pos.sale_completed",
        resource_type="pos_sale",
        resource_id=str(sale.id),
        actor=cashier,
        tenant=tenant,
        metadata={
            "receipt_number": sale.receipt_number,
            "total_amount": str(sale.total_amount),
            "tender_method": sale.tender_method,
        },
    )
    return sale, True
