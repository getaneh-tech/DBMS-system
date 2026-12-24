"""Focused financial reporting integrity tests (purchases vs expenses, paid vs unpaid/cancelled orders)."""
from decimal import Decimal

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.categories.models import ProductCategory
from apps.expenses.models import Expense
from apps.inventory.services import adjust_stock
from apps.orders.models import Order, OrderItem, OrderPaymentStatus, SellerOrder, SellerOrderStatus
from apps.permissions.models import UserRoleAssignment
from apps.pos.services import create_pos_sale
from apps.products.models import Product, ProductStatus
from apps.reports.services import build_business_financial_report
from apps.suppliers.models import Supplier
from apps.suppliers.services import (
    create_purchase_order,
    receive_purchase_order_goods,
    record_supplier_payment,
)
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD


@pytest.fixture
def report_tenant(seeded_pbac):
    owner = create_user_account(
        email="fin_owner@example.et",
        password=STRONG_PASSWORD,
        first_name="Fin",
        last_name="Owner",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    customer = create_user_account(
        email="fin_cust@example.et",
        password=STRONG_PASSWORD,
        first_name="Fin",
        last_name="Customer",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    tenant, _ = create_tenant_with_member(name="Fin Retail", owner=owner)
    UserRoleAssignment.objects.create(user=owner, role=seeded_pbac["business-owner"], tenant=tenant)
    biz = BusinessProfile.objects.create(
        tenant=tenant,
        owner=owner,
        category=BusinessCategory.objects.first(),
        legal_name="Fin Retail PLC",
        display_name="Fin Retail",
        contact_email="fin@example.et",
        contact_phone="+251911223344",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    product = Product.objects.create(
        tenant=tenant,
        business=biz,
        category=ProductCategory.objects.first(),
        name="Coffee Beans 1kg",
        slug="coffee-1kg",
        sku="CB-1",
        price=Decimal("400.00"),
        stock_quantity=0,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    supplier = Supplier.objects.create(tenant=tenant, name="Jimma Roasters")
    return {
        "owner": owner,
        "customer": customer,
        "tenant": tenant,
        "biz": biz,
        "product": product,
        "supplier": supplier,
    }


@pytest.mark.django_db
def test_inventory_purchase_without_sale_not_treated_as_loss(report_tenant):
    s = report_tenant
    po = create_purchase_order(
        tenant=s["tenant"],
        supplier=s["supplier"],
        items_data=[
            {"product_id": str(s["product"].id), "unit_cost": Decimal("200.00"), "quantity_ordered": 10}
        ],
        actor=s["owner"],
    )
    receive_purchase_order_goods(
        tenant=s["tenant"],
        purchase_order=po,
        receipt_items=[{"purchase_order_item_id": str(po.items.first().id), "quantity_received": 10}],
        actor=s["owner"],
    )
    record_supplier_payment(tenant=s["tenant"], purchase_order=po, amount=Decimal("1200.00"), actor=s["owner"])

    rep = build_business_financial_report(tenant=s["tenant"])["summary"]
    assert rep["total_recognized_sales_revenue"] == "0.00"
    assert rep["operating_expenses_total"] == "0.00"
    assert rep["operating_surplus_before_cogs"] == "0.00"
    assert rep["inventory_purchases_ordered_total"] == "2000.00"
    assert rep["inventory_purchases_received_value"] == "2000.00"
    assert rep["supplier_payments_total"] == "1200.00"
    assert rep["unpaid_purchase_order_commitments"] == "800.00"
    assert "supplier_payables_outstanding" not in rep
    assert rep["inventory_units_on_hand"] == 10
    assert rep["cogs"] is None
    assert rep["gross_profit"] is None
    assert rep["net_profit"] is None


@pytest.mark.django_db
def test_partial_sale_pos_marketplace_paid_unpaid_cancelled_expenses_and_stock_adjustments(
    report_tenant,
):
    s = report_tenant
    # Purchase & receive 10 units at 200.00 ETB (2000.00 asset)
    po = create_purchase_order(
        tenant=s["tenant"],
        supplier=s["supplier"],
        items_data=[
            {"product_id": str(s["product"].id), "unit_cost": Decimal("200.00"), "quantity_ordered": 10}
        ],
        actor=s["owner"],
    )
    receive_purchase_order_goods(
        tenant=s["tenant"],
        purchase_order=po,
        receipt_items=[{"purchase_order_item_id": str(po.items.first().id), "quantity_received": 10}],
        actor=s["owner"],
    )

    # Manual stock adjustment (+2 units) must NOT appear as revenue or expense
    adjust_stock(
        tenant=s["tenant"],
        product=s["product"],
        quantity_delta=2,
        reason="Found extra bags",
        actor=s["owner"],
    )

    # POS sale: 2 units * 400.00 = 800.00 - 50.00 discount = 750.00 net + 15% tax (112.50) = 862.50 collected
    create_pos_sale(
        tenant=s["tenant"],
        cashier=s["owner"],
        items_data=[{"product_id": str(s["product"].id), "quantity": 2}],
        discount_amount=Decimal("50.00"),
        tax_rate_percent=Decimal("15.00"),
    )

    # Paid marketplace order: 1 unit * 400.00 = 400.00
    paid_order = Order.objects.create(
        order_number="ORD-FIN-PAID",
        customer=s["customer"],
        payment_status=OrderPaymentStatus.PAID,
        subtotal_amount=Decimal("400.00"),
        total_amount=Decimal("400.00"),
        shipping_snapshot={"recipient_name": "Fin", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )
    paid_sub = SellerOrder.objects.create(
        order=paid_order,
        order_number="ORD-FIN-PAID-1",
        tenant=s["tenant"],
        business=s["biz"],
        status=SellerOrderStatus.CONFIRMED,
        subtotal_amount=Decimal("400.00"),
        total_amount=Decimal("400.00"),
    )
    OrderItem.objects.create(
        seller_order=paid_sub,
        product=s["product"],
        product_name=s["product"].name,
        unit_price=Decimal("400.00"),
        quantity=1,
        line_subtotal=Decimal("400.00"),
    )

    # Unpaid (pending_payment) marketplace order: 300.00 -> tracked separately, NOT in recognized revenue
    pending_order = Order.objects.create(
        order_number="ORD-FIN-PEND",
        customer=s["customer"],
        payment_status=OrderPaymentStatus.PENDING,
        subtotal_amount=Decimal("300.00"),
        total_amount=Decimal("300.00"),
        shipping_snapshot={"recipient_name": "Fin", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )
    SellerOrder.objects.create(
        order=pending_order,
        order_number="ORD-FIN-PEND-1",
        tenant=s["tenant"],
        business=s["biz"],
        status=SellerOrderStatus.PENDING_PAYMENT,
        subtotal_amount=Decimal("300.00"),
        total_amount=Decimal("300.00"),
    )

    # Cancelled marketplace order: 500.00 -> excluded from revenue
    canc_order = Order.objects.create(
        order_number="ORD-FIN-CANC",
        customer=s["customer"],
        payment_status=OrderPaymentStatus.CANCELLED,
        subtotal_amount=Decimal("500.00"),
        total_amount=Decimal("500.00"),
        shipping_snapshot={"recipient_name": "Fin", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )
    SellerOrder.objects.create(
        order=canc_order,
        order_number="ORD-FIN-CANC-1",
        tenant=s["tenant"],
        business=s["biz"],
        status=SellerOrderStatus.CANCELLED,
        subtotal_amount=Decimal("500.00"),
        total_amount=Decimal("500.00"),
    )

    # Operating expense: 250.00
    Expense.objects.create(
        tenant=s["tenant"],
        title="Shop Power",
        amount=Decimal("250.00"),
        expense_date="2026-12-24",
    )

    report = build_business_financial_report(tenant=s["tenant"])
    summary = report["summary"]
    assert summary["pos_net_sales_revenue"] == "750.00"
    assert summary["pos_tax_collected"] == "112.50"
    assert summary["pos_total_collected"] == "862.50"
    assert summary["online_paid_revenue"] == "400.00"
    assert summary["online_pending_payment_revenue"] == "300.00"
    assert summary["online_cancelled_orders_count"] == 1
    assert summary["total_recognized_sales_revenue"] == "1150.00"
    assert summary["operating_expenses_total"] == "250.00"
    assert summary["operating_surplus_before_cogs"] == "900.00"
    assert summary["inventory_purchases_received_value"] == "2000.00"
    assert summary["inventory_units_on_hand"] == 10
    assert report["top_selling_products"][0]["quantity_sold"] == 3


@pytest.mark.django_db
def test_purchase_order_commitments_partial_receipt_cancelled_multiple_pos_and_api_isolation(
    report_tenant, seeded_pbac
):
    from apps.suppliers.models import PurchaseOrderStatus
    from tests.conftest import auth_client_for_user

    s = report_tenant
    # 1. PO created, no goods received (4 * 250 = 1000.00 ordered, 0 received)
    po1 = create_purchase_order(
        tenant=s["tenant"],
        supplier=s["supplier"],
        items_data=[
            {"product_id": str(s["product"].id), "unit_cost": Decimal("250.00"), "quantity_ordered": 4}
        ],
        actor=s["owner"],
    )
    # 2. Second PO from same supplier: 6 * 200 = 1200.00 ordered, partially received (2 units = 400.00)
    po2 = create_purchase_order(
        tenant=s["tenant"],
        supplier=s["supplier"],
        items_data=[
            {"product_id": str(s["product"].id), "unit_cost": Decimal("200.00"), "quantity_ordered": 6}
        ],
        actor=s["owner"],
    )
    receive_purchase_order_goods(
        tenant=s["tenant"],
        purchase_order=po2,
        receipt_items=[{"purchase_order_item_id": str(po2.items.first().id), "quantity_received": 2}],
        actor=s["owner"],
    )
    # 3. Partial payment on po2 (500.00) + full payment on po1 (1000.00) -> 1500.00 paid
    record_supplier_payment(tenant=s["tenant"], purchase_order=po1, amount=Decimal("1000.00"), actor=s["owner"])
    record_supplier_payment(tenant=s["tenant"], purchase_order=po2, amount=Decimal("500.00"), actor=s["owner"])

    # 4. Cancelled PO must be excluded from ordered, received, paid, and commitments
    po_canc = create_purchase_order(
        tenant=s["tenant"],
        supplier=s["supplier"],
        items_data=[
            {"product_id": str(s["product"].id), "unit_cost": Decimal("999.00"), "quantity_ordered": 3}
        ],
        actor=s["owner"],
    )
    po_canc.status = PurchaseOrderStatus.CANCELLED
    po_canc.save(update_fields=["status"])

    # Operating expense 100.00; supplier payment (1500.00) must NOT be counted as an operating expense
    Expense.objects.create(
        tenant=s["tenant"],
        title="Packaging",
        amount=Decimal("100.00"),
        expense_date="2026-12-24",
    )

    owner_client = auth_client_for_user(s["owner"])
    resp = owner_client.get(
        "/api/v1/reports/business/financial/",
        HTTP_X_TENANT_ID=str(s["tenant"].id),
    )
    assert resp.status_code == 200
    summary = resp.data["data"]["summary"]
    assert summary["inventory_purchases_ordered_total"] == "2200.00"
    assert summary["inventory_purchases_received_value"] == "400.00"
    assert summary["supplier_payments_total"] == "1500.00"
    assert summary["unpaid_purchase_order_commitments"] == "700.00"
    assert "supplier_payables_outstanding" not in summary
    assert summary["operating_expenses_total"] == "100.00"

    # Tenant isolation: another tenant cannot read this tenant's financial report
    other_owner = create_user_account(
        email="fin_other@example.et",
        password=STRONG_PASSWORD,
        first_name="Other",
        last_name="Tenant",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    other_tenant, _ = create_tenant_with_member(name="Other Shop", owner=other_owner)
    UserRoleAssignment.objects.create(
        user=other_owner, role=seeded_pbac["business-owner"], tenant=other_tenant
    )
    other_client = auth_client_for_user(other_owner)
    assert (
        other_client.get(
            "/api/v1/reports/business/financial/",
            HTTP_X_TENANT_ID=str(s["tenant"].id),
        ).status_code
        == 403
    )
    other_rep = other_client.get(
        "/api/v1/reports/business/financial/",
        HTTP_X_TENANT_ID=str(other_tenant.id),
    )
    assert other_rep.status_code == 200
    assert other_rep.data["data"]["summary"]["inventory_purchases_ordered_total"] == "0.00"
