"""Phase 5 backend tests: POS, Suppliers, Purchase Orders, Goods Receipts, Expenses, and Financial Reports."""
from decimal import Decimal

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.categories.models import ProductCategory
from apps.inventory.models import StockMovement
from apps.permissions.models import UserRoleAssignment
from apps.products.models import Product, ProductStatus
from apps.tenants.models import BusinessMembership, MembershipStatus
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def phase5_setup(seeded_pbac):
    owner1 = create_user_account(
        email="p5_owner1@example.com",
        password=STRONG_PASSWORD,
        first_name="Dawit",
        last_name="Owner",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    staff1 = create_user_account(
        email="p5_staff1@example.com",
        password=STRONG_PASSWORD,
        first_name="Mulu",
        last_name="Staff",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    owner2 = create_user_account(
        email="p5_owner2@example.com",
        password=STRONG_PASSWORD,
        first_name="Hana",
        last_name="Other",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )

    t1, _ = create_tenant_with_member(name="Addis Retail", owner=owner1)
    BusinessMembership.objects.create(tenant=t1, user=staff1, status=MembershipStatus.ACTIVE)
    UserRoleAssignment.objects.create(user=owner1, role=seeded_pbac["business-owner"], tenant=t1)
    UserRoleAssignment.objects.create(user=staff1, role=seeded_pbac["business-staff"], tenant=t1)

    t2, _ = create_tenant_with_member(name="Hawassa Shop", owner=owner2)
    UserRoleAssignment.objects.create(user=owner2, role=seeded_pbac["business-owner"], tenant=t2)

    biz_cat = BusinessCategory.objects.first()
    b1 = BusinessProfile.objects.create(
        tenant=t1,
        owner=owner1,
        category=biz_cat,
        legal_name="Addis Retail PLC",
        display_name="Addis Retail",
        contact_email="p5b1@ex.et",
        contact_phone="+251911223344",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    BusinessProfile.objects.create(
        tenant=t2,
        owner=owner2,
        category=biz_cat,
        legal_name="Hawassa Shop PLC",
        display_name="Hawassa Shop",
        contact_email="p5b2@ex.et",
        contact_phone="+251911223355",
        city="Hawassa",
        verification_status=VerificationStatus.APPROVED,
    )

    cat = ProductCategory.objects.first()
    prod1 = Product.objects.create(
        tenant=t1,
        business=b1,
        category=cat,
        name="Ethiopian Honey 500g",
        slug="honey-500g",
        sku="HNY-500",
        price=Decimal("400.00"),
        stock_quantity=10,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    return {
        "owner1": owner1,
        "staff1": staff1,
        "owner2": owner2,
        "t1": t1,
        "t2": t2,
        "prod1": prod1,
    }


@pytest.mark.django_db
def test_pos_session_sale_inventory_sync_and_idempotency(phase5_setup):
    s = phase5_setup
    c = auth_client_for_user(s["owner1"])
    headers = {"HTTP_X_TENANT_ID": str(s["t1"].id)}

    sess = c.post("/api/v1/pos/sessions/", {"opening_cash": "500.00"}, format="json", **headers)
    assert sess.status_code == 201
    session_id = sess.data["data"]["id"]

    # POS sale: 3 * 400 = 1200 - 100 discount = 1100 + 15% tax (165.00) = 1265.00
    sale = c.post(
        "/api/v1/pos/sales/",
        {
            "session_id": session_id,
            "tender_method": "cash",
            "discount_amount": "100.00",
            "tax_rate_percent": "15.00",
            "amount_tendered": "1500.00",
            "idempotency_key": "pos-k1",
            "items": [{"product_id": str(s["prod1"].id), "quantity": 3}],
        },
        format="json",
        **headers,
    )
    assert sale.status_code == 201
    assert sale.data["data"]["subtotal_amount"] == "1200.00"
    assert sale.data["data"]["tax_amount"] == "165.00"
    assert sale.data["data"]["total_amount"] == "1265.00"
    assert sale.data["data"]["change_due"] == "235.00"

    s["prod1"].refresh_from_db()
    assert s["prod1"].stock_quantity == 7

    # Idempotency replay does not double-deduct stock
    replay = c.post(
        "/api/v1/pos/sales/",
        {
            "session_id": session_id,
            "tender_method": "cash",
            "idempotency_key": "pos-k1",
            "items": [{"product_id": str(s["prod1"].id), "quantity": 3}],
        },
        format="json",
        **headers,
    )
    assert replay.status_code == 200
    s["prod1"].refresh_from_db()
    assert s["prod1"].stock_quantity == 7

    # Close session verifies expected_cash = 500 + 1265 = 1765.00
    closed = c.post(
        f"/api/v1/pos/sessions/{session_id}/close/",
        {"closing_cash_declared": "1765.00"},
        format="json",
        **headers,
    )
    assert closed.status_code == 200
    assert closed.data["data"]["expected_cash"] == "1765.00"


@pytest.mark.django_db
def test_suppliers_purchase_orders_goods_receipt_expenses_and_reports(phase5_setup):
    s = phase5_setup
    c = auth_client_for_user(s["owner1"])
    headers = {"HTTP_X_TENANT_ID": str(s["t1"].id)}

    sup = c.post(
        "/api/v1/suppliers/",
        {"name": "Tigray Honey Co", "phone_number": "+251911778899"},
        format="json",
        **headers,
    )
    assert sup.status_code == 201
    sup_id = sup.data["data"]["id"]

    po = c.post(
        "/api/v1/suppliers/purchase-orders/",
        {
            "supplier_id": sup_id,
            "items": [
                {"product_id": str(s["prod1"].id), "unit_cost": "200.00", "quantity_ordered": 5}
            ],
        },
        format="json",
        **headers,
    )
    assert po.status_code == 201
    po_id = po.data["data"]["id"]
    po_item_id = po.data["data"]["items"][0]["id"]
    assert po.data["data"]["total_amount"] == "1000.00"

    # Receive 5 units -> stock_quantity increases 10 -> 15
    rec = c.post(
        f"/api/v1/suppliers/purchase-orders/{po_id}/receive/",
        {"items": [{"purchase_order_item_id": po_item_id, "quantity_received": 5}]},
        format="json",
        **headers,
    )
    assert rec.status_code == 201
    s["prod1"].refresh_from_db()
    assert s["prod1"].stock_quantity == 15
    assert StockMovement.objects.filter(product=s["prod1"], movement_type="restock").exists()

    # Over-receiving fails
    over_rec = c.post(
        f"/api/v1/suppliers/purchase-orders/{po_id}/receive/",
        {"items": [{"purchase_order_item_id": po_item_id, "quantity_received": 1}]},
        format="json",
        **headers,
    )
    assert over_rec.status_code == 400

    # Record supplier payment
    pay = c.post(
        f"/api/v1/suppliers/purchase-orders/{po_id}/pay/",
        {"amount": "1000.00"},
        format="json",
        **headers,
    )
    assert pay.status_code == 200
    assert pay.data["data"]["payment_status"] == "paid"

    # Record expense
    exp = c.post(
        "/api/v1/expenses/",
        {"title": "Electricity Bill", "amount": "250.00", "expense_date": "2026-12-24"},
        format="json",
        **headers,
    )
    assert exp.status_code == 201

    # Complete a POS sale (2 * 400 = 800.00)
    sale = c.post(
        "/api/v1/pos/sales/",
        {"tender_method": "cash", "items": [{"product_id": str(s["prod1"].id), "quantity": 2}]},
        format="json",
        **headers,
    )
    assert sale.status_code == 201

    # Financial report distinguishes recognized revenue (800), operating expenses (250),
    # operating surplus before COGS (550), and inventory purchase asset (1000) without expensing POs.
    rep = c.get("/api/v1/reports/business/financial/", **headers)
    assert rep.status_code == 200
    summary = rep.data["data"]["summary"]
    assert summary["pos_net_sales_revenue"] == "800.00"
    assert summary["operating_expenses_total"] == "250.00"
    assert summary["operating_surplus_before_cogs"] == "550.00"
    assert summary["inventory_purchases_ordered_total"] == "1000.00"
    assert summary["inventory_purchases_received_value"] == "1000.00"
    assert summary["supplier_payments_total"] == "1000.00"
    assert summary["cogs"] is None
    assert summary["net_profit"] is None


@pytest.mark.django_db
def test_phase5_pbac_and_cross_tenant_isolation(phase5_setup):
    s = phase5_setup
    staff_client = auth_client_for_user(s["staff1"])
    other_owner = auth_client_for_user(s["owner2"])
    t1_headers = {"HTTP_X_TENANT_ID": str(s["t1"].id)}
    t2_headers = {"HTTP_X_TENANT_ID": str(s["t2"].id)}

    # Staff can view suppliers/expenses and sell at POS, but CANNOT manage suppliers, expenses, or view financial reports
    assert staff_client.get("/api/v1/suppliers/", **t1_headers).status_code == 200
    assert (
        staff_client.post("/api/v1/suppliers/", {"name": "Blocked"}, format="json", **t1_headers).status_code
        == 403
    )
    assert (
        staff_client.post(
            "/api/v1/expenses/",
            {"title": "Blocked", "amount": "10.00", "expense_date": "2026-12-24"},
            format="json",
            **t1_headers,
        ).status_code
        == 403
    )
    assert staff_client.get("/api/v1/reports/business/financial/", **t1_headers).status_code == 403

    # Tenant 2 owner cannot access Tenant 1 headers or sell Tenant 1 products
    assert other_owner.get("/api/v1/suppliers/", **t1_headers).status_code == 403
    assert (
        other_owner.post(
            "/api/v1/pos/sales/",
            {"tender_method": "cash", "items": [{"product_id": str(s["prod1"].id), "quantity": 1}]},
            format="json",
            **t2_headers,
        ).status_code
        == 400
    )
