"""Tenant-scoped financial & operational report aggregation services."""
from datetime import date
from decimal import Decimal

from django.db.models import F, Sum
from django.db.models.functions import Coalesce

from apps.expenses.models import Expense
from apps.inventory.models import StockBalance
from apps.orders.models import OrderItem, OrderPaymentStatus, SellerOrder, SellerOrderStatus
from apps.pos.models import POSSale, POSSaleItem, POSSaleStatus
from apps.suppliers.models import GoodsReceiptItem, PurchaseOrder, PurchaseOrderStatus


def build_business_financial_report(
    *,
    tenant,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """
    Compute defensible operational financial summaries for a tenant.

    Distinguishes recognized sales revenue (POS net sales + paid online orders),
    pending-payment online orders, operating expenses, inventory purchase/receipt value,
    and supplier payments. Does NOT treat inventory purchases as operating expenses and
    reports COGS/Gross Profit as unavailable until per-unit cost tracking is added.
    """
    pos_qs = POSSale.objects.filter(tenant=tenant, status=POSSaleStatus.COMPLETED)
    active_online_qs = SellerOrder.objects.filter(tenant=tenant).exclude(
        status__in=[SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED]
    )
    paid_online_qs = active_online_qs.filter(order__payment_status=OrderPaymentStatus.PAID)
    pending_online_qs = active_online_qs.filter(order__payment_status=OrderPaymentStatus.PENDING)
    cancelled_online_qs = SellerOrder.objects.filter(
        tenant=tenant,
        status__in=[SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED],
    )
    expense_qs = Expense.objects.filter(tenant=tenant)
    po_qs = PurchaseOrder.objects.filter(tenant=tenant).exclude(
        status=PurchaseOrderStatus.CANCELLED
    )
    receipt_items_qs = GoodsReceiptItem.objects.filter(receipt__tenant=tenant).exclude(
        purchase_order_item__purchase_order__status=PurchaseOrderStatus.CANCELLED
    )

    if start_date:
        pos_qs = pos_qs.filter(created_at__date__gte=start_date)
        paid_online_qs = paid_online_qs.filter(created_at__date__gte=start_date)
        pending_online_qs = pending_online_qs.filter(created_at__date__gte=start_date)
        cancelled_online_qs = cancelled_online_qs.filter(created_at__date__gte=start_date)
        expense_qs = expense_qs.filter(expense_date__gte=start_date)
        po_qs = po_qs.filter(created_at__date__gte=start_date)
        receipt_items_qs = receipt_items_qs.filter(receipt__received_at__date__gte=start_date)
    if end_date:
        pos_qs = pos_qs.filter(created_at__date__lte=end_date)
        paid_online_qs = paid_online_qs.filter(created_at__date__lte=end_date)
        pending_online_qs = pending_online_qs.filter(created_at__date__lte=end_date)
        cancelled_online_qs = cancelled_online_qs.filter(created_at__date__lte=end_date)
        expense_qs = expense_qs.filter(expense_date__lte=end_date)
        po_qs = po_qs.filter(created_at__date__lte=end_date)
        receipt_items_qs = receipt_items_qs.filter(receipt__received_at__date__lte=end_date)

    pos_agg = pos_qs.aggregate(
        gross_sales=Coalesce(Sum("subtotal_amount"), Decimal("0.00")),
        discounts=Coalesce(Sum("discount_amount"), Decimal("0.00")),
        tax=Coalesce(Sum("tax_amount"), Decimal("0.00")),
        collected=Coalesce(Sum("total_amount"), Decimal("0.00")),
    )
    pos_gross = Decimal(pos_agg["gross_sales"]).quantize(Decimal("0.01"))
    pos_discounts = Decimal(pos_agg["discounts"]).quantize(Decimal("0.01"))
    pos_net_sales = (pos_gross - pos_discounts).quantize(Decimal("0.01"))
    pos_tax = Decimal(pos_agg["tax"]).quantize(Decimal("0.01"))
    pos_total_collected = Decimal(pos_agg["collected"]).quantize(Decimal("0.01"))

    online_paid_rev = Decimal(
        paid_online_qs.aggregate(total=Coalesce(Sum("subtotal_amount"), Decimal("0.00")))["total"]
    ).quantize(Decimal("0.01"))
    online_pending_rev = Decimal(
        pending_online_qs.aggregate(total=Coalesce(Sum("subtotal_amount"), Decimal("0.00")))["total"]
    ).quantize(Decimal("0.01"))

    total_recognized_sales_revenue = (pos_net_sales + online_paid_rev).quantize(Decimal("0.01"))

    expenses_total = Decimal(
        expense_qs.aggregate(total=Coalesce(Sum("amount"), Decimal("0.00")))["total"]
    ).quantize(Decimal("0.01"))

    purchases_ordered = Decimal(
        po_qs.aggregate(total=Coalesce(Sum("total_amount"), Decimal("0.00")))["total"]
    ).quantize(Decimal("0.01"))
    supplier_payments_total = Decimal(
        po_qs.aggregate(total=Coalesce(Sum("amount_paid"), Decimal("0.00")))["total"]
    ).quantize(Decimal("0.01"))
    unpaid_purchase_order_commitments = max(
        Decimal("0.00"), (purchases_ordered - supplier_payments_total).quantize(Decimal("0.01"))
    )

    received_value_raw = receipt_items_qs.aggregate(
        total=Coalesce(
            Sum(F("quantity_received") * F("purchase_order_item__unit_cost")),
            Decimal("0.00"),
        )
    )["total"]
    inventory_received_value = Decimal(received_value_raw).quantize(Decimal("0.01"))

    # Operating surplus before COGS = Recognized Sales Revenue - Operating Expenses.
    # Inventory purchases are asset acquisitions, not operating expenses.
    operating_surplus_before_cogs = (total_recognized_sales_revenue - expenses_total).quantize(
        Decimal("0.01")
    )

    expenses_by_category = [
        {
            "category": row["category__name"] or "Uncategorized",
            "total": str(Decimal(row["total"]).quantize(Decimal("0.01"))),
        }
        for row in expense_qs.values("category__name")
        .annotate(total=Coalesce(Sum("amount"), Decimal("0.00")))
        .order_by("-total")
    ]

    # Top-selling products combine completed POS sales + paid online orders only
    product_totals: dict[str, dict] = {}
    for row in (
        OrderItem.objects.filter(seller_order__in=paid_online_qs)
        .values("product_id", "product_name")
        .annotate(qty=Sum("quantity"), rev=Sum("line_subtotal"))
    ):
        pid = str(row["product_id"])
        product_totals[pid] = {
            "product_id": pid,
            "product_name": row["product_name"],
            "quantity_sold": int(row["qty"] or 0),
            "revenue": Decimal(row["rev"] or "0.00"),
        }

    for row in (
        POSSaleItem.objects.filter(sale__in=pos_qs)
        .values("product_id", "product_name")
        .annotate(qty=Sum("quantity"), rev=Sum("line_subtotal"))
    ):
        pid = str(row["product_id"])
        if pid in product_totals:
            product_totals[pid]["quantity_sold"] += int(row["qty"] or 0)
            product_totals[pid]["revenue"] += Decimal(row["rev"] or "0.00")
        else:
            product_totals[pid] = {
                "product_id": pid,
                "product_name": row["product_name"],
                "quantity_sold": int(row["qty"] or 0),
                "revenue": Decimal(row["rev"] or "0.00"),
            }

    top_products = sorted(
        [
            {**item, "revenue": str(item["revenue"].quantize(Decimal("0.01")))}
            for item in product_totals.values()
        ],
        key=lambda x: Decimal(x["revenue"]),
        reverse=True,
    )[:10]

    stock_agg = StockBalance.objects.filter(tenant=tenant).aggregate(
        on_hand=Coalesce(Sum("quantity_on_hand"), 0),
        reserved=Coalesce(Sum("reserved_quantity"), 0),
    )
    low_stock_count = StockBalance.objects.filter(
        tenant=tenant,
        quantity_on_hand__lte=F("reserved_quantity") + F("low_stock_threshold"),
    ).count()

    return {
        "currency": "ETB",
        "disclaimer": (
            "Operational financial summary only, not a statutory or tax accounting filing. "
            "Inventory purchases are asset acquisitions and are not expensed in operating expenses. "
            "Cost of Goods Sold (COGS) and Gross/Net Profit require per-unit cost valuation on sales."
        ),
        "period": {
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
        },
        "summary": {
            "pos_sales_count": pos_qs.count(),
            "online_paid_orders_count": paid_online_qs.count(),
            "online_pending_orders_count": pending_online_qs.count(),
            "online_cancelled_orders_count": cancelled_online_qs.count(),
            "pos_net_sales_revenue": str(pos_net_sales),
            "pos_discounts": str(pos_discounts),
            "pos_tax_collected": str(pos_tax),
            "pos_total_collected": str(pos_total_collected),
            "online_paid_revenue": str(online_paid_rev),
            "online_pending_payment_revenue": str(online_pending_rev),
            "total_recognized_sales_revenue": str(total_recognized_sales_revenue),
            "operating_expenses_total": str(expenses_total),
            "operating_surplus_before_cogs": str(operating_surplus_before_cogs),
            "inventory_purchases_ordered_total": str(purchases_ordered),
            "inventory_purchases_received_value": str(inventory_received_value),
            "supplier_payments_total": str(supplier_payments_total),
            "unpaid_purchase_order_commitments": str(unpaid_purchase_order_commitments),
            "inventory_units_on_hand": int(stock_agg["on_hand"] or 0),
            "inventory_units_reserved": int(stock_agg["reserved"] or 0),
            "low_stock_items": low_stock_count,
            "cogs": None,
            "gross_profit": None,
            "net_profit": None,
            "cogs_status": "unavailable",
            "cogs_note": (
                "COGS, Gross Profit, and Net Profit are not calculated because per-sale "
                "inventory cost valuation (FIFO/weighted-average) is not yet enabled."
            ),
        },
        "expenses_by_category": expenses_by_category,
        "top_selling_products": top_products,
    }
