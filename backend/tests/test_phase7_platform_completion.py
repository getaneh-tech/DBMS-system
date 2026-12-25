"""Phase 7 tests: Commission rules & historical ledger, subscriptions, date-filtered analytics, and PBAC."""
from decimal import Decimal

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.categories.models import ProductCategory
from apps.customers.models import CustomerAddress
from apps.orders.models import Order, OrderItem, OrderPaymentStatus, SellerOrder, SellerOrderStatus
from apps.orders.services import transition_seller_order_status
from apps.payments.models import Payment, PaymentProvider
from apps.payments.services import confirm_manual_payment
from apps.permissions.models import UserRoleAssignment
from apps.platform.models import CommissionRecord, CommissionStatus, SubscriptionStatus
from apps.products.models import Product, ProductStatus
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def phase7_setup(seeded_pbac, active_customer):
    admin = create_user_account(
        email="p7_admin@example.et",
        password=STRONG_PASSWORD,
        first_name="P7",
        last_name="Admin",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(
        user=admin, role=seeded_pbac["platform-admin"], tenant=None
    )

    vendor = create_user_account(
        email="p7_vendor@example.et",
        password=STRONG_PASSWORD,
        first_name="P7",
        last_name="Vendor",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    tenant, _ = create_tenant_with_member(name="P7 Store", owner=vendor)
    UserRoleAssignment.objects.create(user=vendor, role=seeded_pbac["business-owner"], tenant=tenant)

    biz_cat = BusinessCategory.objects.first()
    biz = BusinessProfile.objects.create(
        tenant=tenant,
        owner=vendor,
        category=biz_cat,
        legal_name="P7 Store PLC",
        display_name="P7 Store",
        contact_email="p7@ex.et",
        contact_phone="+251911223344",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    prod = Product.objects.create(
        tenant=tenant,
        business=biz,
        category=ProductCategory.objects.first(),
        name="P7 Laptop Stand",
        slug="p7-stand",
        sku="P7-1",
        price=Decimal("2000.00"),
        stock_quantity=10,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    CustomerAddress.objects.create(
        user=active_customer,
        label="Home",
        recipient_name="Selam",
        phone_number="+251911000111",
        city="Addis Ababa",
        address_line="Bole",
        is_default=True,
    )
    return {
        "admin": admin,
        "vendor": vendor,
        "customer": active_customer,
        "tenant": tenant,
        "biz": biz,
        "biz_cat": biz_cat,
        "prod": prod,
    }


@pytest.mark.django_db
def test_commission_rules_historical_snapshot_reversal_settlement_and_analytics(phase7_setup):
    s = phase7_setup
    adm = auth_client_for_user(s["admin"])
    cust = auth_client_for_user(s["customer"])
    vend = auth_client_for_user(s["vendor"])

    # Non-admin cannot create commission rules
    assert (
        vend.post(
            "/api/v1/platform/commissions/rules/",
            {"name": "Hack", "rate_percent": "1.00"},
            format="json",
        ).status_code
        == 403
    )

    # Admin creates a 10.00% default commission rule
    r1 = adm.post(
        "/api/v1/platform/commissions/rules/",
        {"name": "Default 10%", "rate_percent": "10.00", "is_active": True},
        format="json",
    )
    assert r1.status_code == 201

    # Order + pending payment -> payment confirmed -> CommissionRecord(10%, 200.00, seller_net=1800.00)
    order = Order.objects.create(
        order_number="ORD-P7-1",
        customer=s["customer"],
        payment_status=OrderPaymentStatus.PENDING,
        subtotal_amount=Decimal("2000.00"),
        total_amount=Decimal("2000.00"),
        shipping_snapshot={"recipient_name": "Selam", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )
    so = SellerOrder.objects.create(
        order=order,
        order_number="ORD-P7-1-1",
        tenant=s["tenant"],
        business=s["biz"],
        status=SellerOrderStatus.PENDING_PAYMENT,
        subtotal_amount=Decimal("2000.00"),
        total_amount=Decimal("2000.00"),
    )
    OrderItem.objects.create(
        seller_order=so,
        product=s["prod"],
        product_name=s["prod"].name,
        unit_price=Decimal("2000.00"),
        quantity=1,
        line_subtotal=Decimal("2000.00"),
    )
    pay = Payment.objects.create(
        order=order,
        customer=s["customer"],
        provider=PaymentProvider.CASH_ON_DELIVERY,
        amount=Decimal("2000.00"),
        idempotency_key="p7-pay-1",
        provider_reference="COD-P7-1",
    )
    confirm_manual_payment(payment=pay, actor=s["admin"])

    rec = CommissionRecord.objects.get(seller_order=so)
    assert rec.applied_rate_percent == Decimal("10.00")
    assert rec.commission_amount == Decimal("200.00")
    assert rec.seller_net_amount == Decimal("1800.00")
    assert rec.status == CommissionStatus.EARNED

    # Changing the commission rule to 15% does NOT rewrite historical CommissionRecord
    r2 = adm.post(
        "/api/v1/platform/commissions/rules/",
        {"name": "Default 15%", "rate_percent": "15.00", "is_active": True},
        format="json",
    )
    assert r2.status_code == 201
    rec.refresh_from_db()
    assert rec.applied_rate_percent == Decimal("10.00")

    # Analytics reflects paid_gmv=2000.00 and commission_earned_total=200.00
    an = adm.get("/api/v1/platform/analytics/")
    assert an.status_code == 200
    assert an.data["data"]["marketplace"]["paid_gmv"] == "2000.00"
    assert an.data["data"]["marketplace"]["commission_earned_total"] == "200.00"

    # Invalid date format rejected with 400
    assert adm.get("/api/v1/platform/analytics/?start_date=not-a-date").status_code == 400

    # Settle commission record; cannot settle twice
    stl = adm.post(f"/api/v1/platform/commissions/records/{rec.id}/settle/")
    assert stl.status_code == 200
    assert stl.data["data"]["status"] == CommissionStatus.SETTLED
    assert adm.post(f"/api/v1/platform/commissions/records/{rec.id}/settle/").status_code == 400

    # Create a second order and cancel it -> commission reversed
    order2 = Order.objects.create(
        order_number="ORD-P7-2",
        customer=s["customer"],
        payment_status=OrderPaymentStatus.PENDING,
        subtotal_amount=Decimal("1000.00"),
        total_amount=Decimal("1000.00"),
        shipping_snapshot={"recipient_name": "Selam", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )
    so2 = SellerOrder.objects.create(
        order=order2,
        order_number="ORD-P7-2-1",
        tenant=s["tenant"],
        business=s["biz"],
        status=SellerOrderStatus.PENDING_PAYMENT,
        subtotal_amount=Decimal("1000.00"),
        total_amount=Decimal("1000.00"),
    )
    pay2 = Payment.objects.create(
        order=order2,
        customer=s["customer"],
        provider=PaymentProvider.CASH_ON_DELIVERY,
        amount=Decimal("1000.00"),
        idempotency_key="p7-pay-2",
        provider_reference="COD-P7-2",
    )
    confirm_manual_payment(payment=pay2, actor=s["admin"])
    rec2 = CommissionRecord.objects.get(seller_order=so2)
    assert rec2.commission_amount == Decimal("150.00")

    transition_seller_order_status(
        seller_order=so2,
        new_status=SellerOrderStatus.CANCELLED,
        actor=s["customer"],
        reason="Cancelled",
        is_customer=True,
    )
    rec2.refresh_from_db()
    assert rec2.status == CommissionStatus.REVERSED
    assert cust.get("/api/v1/platform/commissions/records/").status_code == 403


@pytest.mark.django_db
def test_subscription_plans_and_tenant_assignments(phase7_setup):
    s = phase7_setup
    adm = auth_client_for_user(s["admin"])
    vend = auth_client_for_user(s["vendor"])
    cust = auth_client_for_user(s["customer"])

    # Vendor cannot create plans or assign subscriptions
    assert (
        vend.post(
            "/api/v1/platform/subscriptions/plans/",
            {"name": "Hack", "code": "hack", "monthly_price": "0.00"},
            format="json",
        ).status_code
        == 403
    )

    plan = adm.post(
        "/api/v1/platform/subscriptions/plans/",
        {
            "name": "Pro",
            "code": "pro",
            "monthly_price": "1500.00",
            "max_products": 500,
            "max_branches": 5,
            "max_employees": 25,
        },
        format="json",
    )
    assert plan.status_code == 201
    plan_id = plan.data["data"]["id"]

    assign = adm.post(
        "/api/v1/platform/subscriptions/assign/",
        {
            "tenant_id": str(s["tenant"].id),
            "plan_id": plan_id,
            "status": SubscriptionStatus.ACTIVE,
        },
        format="json",
    )
    assert assign.status_code == 200
    assert assign.data["data"]["plan_code"] == "pro"

    # Vendor can read their own tenant's subscription
    my_sub = vend.get(
        "/api/v1/platform/subscriptions/my/",
        HTTP_X_TENANT_ID=str(s["tenant"].id),
    )
    assert my_sub.status_code == 200
    assert my_sub.data["data"]["max_products"] == 500

    # Customer cannot list all business subscriptions
    assert cust.get("/api/v1/platform/subscriptions/").status_code == 403
