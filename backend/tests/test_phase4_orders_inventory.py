"""Phase 4 backend tests: multi-vendor checkout, inventory locking, order lifecycle, and isolation."""
from decimal import Decimal
from unittest.mock import patch

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.cart.models import Cart, CartItem
from apps.categories.models import ProductCategory
from apps.customers.models import CustomerAddress
from apps.inventory.models import StockBalance, StockMovement
from apps.orders.models import Order, SellerOrderStatus
from apps.permissions.models import UserRoleAssignment
from apps.products.models import Product, ProductStatus
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


def _create_approved_vendor(owner_user, seeded_pbac, name: str, email: str):
    tenant, _ = create_tenant_with_member(name=name, owner=owner_user)
    UserRoleAssignment.objects.create(
        user=owner_user, role=seeded_pbac["business-owner"], tenant=tenant
    )
    biz_cat = BusinessCategory.objects.first()
    business = BusinessProfile.objects.create(
        tenant=tenant,
        owner=owner_user,
        category=biz_cat,
        legal_name=f"{name} PLC",
        display_name=name,
        contact_email=email,
        contact_phone="+251911223344",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    return tenant, business


@pytest.fixture
def multi_vendor_setup(active_customer, seeded_pbac):
    owner1 = create_user_account(
        email="vendor1@example.com",
        password=STRONG_PASSWORD,
        first_name="Abebe",
        last_name="Kebede",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    owner2 = create_user_account(
        email="vendor2@example.com",
        password=STRONG_PASSWORD,
        first_name="Sara",
        last_name="Hailu",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    tenant1, biz1 = _create_approved_vendor(owner1, seeded_pbac, "Alpha Electronics", "v1@ex.et")
    tenant2, biz2 = _create_approved_vendor(owner2, seeded_pbac, "Beta Fashion", "v2@ex.et")

    cat = ProductCategory.objects.first()
    p1 = Product.objects.create(
        tenant=tenant1,
        business=biz1,
        category=cat,
        name="Wireless Mouse",
        slug="wireless-mouse",
        sku="WM-001",
        price=Decimal("1200.00"),
        stock_quantity=10,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    p2 = Product.objects.create(
        tenant=tenant2,
        business=biz2,
        category=cat,
        name="Cotton Jacket",
        slug="cotton-jacket",
        sku="CJ-002",
        price=Decimal("2500.00"),
        discounted_price=Decimal("2000.00"),
        stock_quantity=5,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    address = CustomerAddress.objects.create(
        user=active_customer,
        label="Home",
        recipient_name="Selam Tadesse",
        phone_number="+251911000111",
        city="Addis Ababa",
        address_line="Bole Medhanialem",
        is_default=True,
    )
    return {
        "customer": active_customer,
        "owner1": owner1,
        "owner2": owner2,
        "tenant1": tenant1,
        "tenant2": tenant2,
        "p1": p1,
        "p2": p2,
        "address": address,
    }


@pytest.mark.django_db
def test_multi_vendor_checkout_snapshots_idempotency_and_stock_reservation(multi_vendor_setup):
    s = multi_vendor_setup
    client = auth_client_for_user(s["customer"])

    cart = Cart.objects.create(user=s["customer"])
    CartItem.objects.create(cart=cart, product=s["p1"], tenant=s["tenant1"], quantity=2)
    CartItem.objects.create(cart=cart, product=s["p2"], tenant=s["tenant2"], quantity=1)

    resp = client.post(
        "/api/v1/orders/checkout/",
        {
            "address_id": str(s["address"].id),
            "idempotency_key": "chk-key-101",
            "notes": "Call on arrival",
        },
        format="json",
    )
    assert resp.status_code == 201
    data = resp.data["data"]
    assert data["subtotal_amount"] == "4400.00"
    assert data["total_amount"] == "4400.00"
    assert len(data["seller_orders"]) == 2
    assert CartItem.objects.filter(cart=cart).count() == 0

    # Verify stock reservation reduced available stock
    s["p1"].refresh_from_db()
    s["p2"].refresh_from_db()
    assert s["p1"].stock_quantity == 8
    assert s["p2"].stock_quantity == 4

    # Idempotency replay must return existing order without double-deducting stock
    replay = client.post(
        "/api/v1/orders/checkout/",
        {
            "address_id": str(s["address"].id),
            "idempotency_key": "chk-key-101",
        },
        format="json",
    )
    assert replay.status_code == 200
    assert replay.data["data"]["id"] == data["id"]
    s["p1"].refresh_from_db()
    assert s["p1"].stock_quantity == 8

    # Product price change after checkout must not alter historical OrderItem snapshot
    s["p1"].price = Decimal("9999.00")
    s["p1"].save()
    order_detail = client.get(f"/api/v1/orders/my/{data['id']}/")
    assert order_detail.status_code == 200
    sub1 = next(
        so for so in order_detail.data["data"]["seller_orders"] if str(so["tenant"]) == str(s["tenant1"].id)
    )
    assert sub1["items"][0]["unit_price"] == "1200.00"


@pytest.mark.django_db
def test_checkout_insufficient_stock_rolls_back_atomically(multi_vendor_setup):
    s = multi_vendor_setup
    client = auth_client_for_user(s["customer"])

    cart = Cart.objects.create(user=s["customer"])
    CartItem.objects.create(cart=cart, product=s["p1"], tenant=s["tenant1"], quantity=2)
    CartItem.objects.create(cart=cart, product=s["p2"], tenant=s["tenant2"], quantity=99)

    resp = client.post(
        "/api/v1/orders/checkout/",
        {"address_id": str(s["address"].id), "idempotency_key": "chk-fail-1"},
        format="json",
    )
    assert resp.status_code == 400
    assert Order.objects.count() == 0
    s["p1"].refresh_from_db()
    assert s["p1"].stock_quantity == 10
    assert CartItem.objects.filter(cart=cart).count() == 2


@pytest.mark.django_db
def test_customer_and_tenant_isolation_and_lifecycle_transitions(
    multi_vendor_setup, other_customer
):
    s = multi_vendor_setup
    cust_client = auth_client_for_user(s["customer"])
    other_cust_client = auth_client_for_user(other_customer)
    v1_client = auth_client_for_user(s["owner1"])
    v2_client = auth_client_for_user(s["owner2"])

    cart = Cart.objects.create(user=s["customer"])
    CartItem.objects.create(cart=cart, product=s["p1"], tenant=s["tenant1"], quantity=3)

    checkout = cust_client.post(
        "/api/v1/orders/checkout/",
        {"address_id": str(s["address"].id), "idempotency_key": "chk-iso-1"},
        format="json",
    )
    assert checkout.status_code == 201
    order_id = checkout.data["data"]["id"]
    seller_order_id = checkout.data["data"]["seller_orders"][0]["id"]

    # Another customer cannot view or cancel this order
    assert other_cust_client.get(f"/api/v1/orders/my/{order_id}/").status_code == 404
    assert (
        other_cust_client.post(
            f"/api/v1/orders/my/vendor-orders/{seller_order_id}/cancel/",
            {"reason": "Hijack"},
            format="json",
        ).status_code
        == 404
    )

    # Vendor 2 cannot view or transition Vendor 1's SellerOrder
    assert (
        v2_client.get(
            f"/api/v1/orders/business/{seller_order_id}/",
            HTTP_X_TENANT_ID=str(s["tenant2"].id),
        ).status_code
        == 404
    )
    assert (
        v2_client.post(
            f"/api/v1/orders/business/{seller_order_id}/transition/",
            {"status": "confirmed"},
            format="json",
            HTTP_X_TENANT_ID=str(s["tenant2"].id),
        ).status_code
        == 404
    )

    # Invalid jump transition pending_payment -> delivered is rejected
    bad_jump = v1_client.post(
        f"/api/v1/orders/business/{seller_order_id}/transition/",
        {"status": "delivered"},
        format="json",
        HTTP_X_TENANT_ID=str(s["tenant1"].id),
    )
    assert bad_jump.status_code == 400

    # Valid transition pending_payment -> confirmed commits stock reservation
    confirm = v1_client.post(
        f"/api/v1/orders/business/{seller_order_id}/transition/",
        {"status": "confirmed", "reason": "Accepted by vendor"},
        format="json",
        HTTP_X_TENANT_ID=str(s["tenant1"].id),
    )
    assert confirm.status_code == 200
    assert confirm.data["data"]["status"] == SellerOrderStatus.CONFIRMED
    bal = StockBalance.objects.get(product=s["p1"])
    assert bal.quantity_on_hand == 7
    assert bal.reserved_quantity == 0

    # Customer cancels confirmed order -> stock is restored cleanly
    cancel = cust_client.post(
        f"/api/v1/orders/my/vendor-orders/{seller_order_id}/cancel/",
        {"reason": "Changed my mind"},
        format="json",
    )
    assert cancel.status_code == 200
    assert cancel.data["data"]["status"] == SellerOrderStatus.CANCELLED
    s["p1"].refresh_from_db()
    assert s["p1"].stock_quantity == 10
    assert StockMovement.objects.filter(product=s["p1"]).count() >= 3


@pytest.mark.django_db
def test_inventory_adjustment_prevents_below_reserved_and_notification_failure_safe(
    multi_vendor_setup,
):
    s = multi_vendor_setup
    cust_client = auth_client_for_user(s["customer"])
    v1_client = auth_client_for_user(s["owner1"])

    cart = Cart.objects.create(user=s["customer"])
    CartItem.objects.create(cart=cart, product=s["p1"], tenant=s["tenant1"], quantity=4)

    # Notification failure must not roll back a valid checkout
    with patch("apps.notifications.services.send_mail", side_effect=RuntimeError("SMTP down")):
        checkout = cust_client.post(
            "/api/v1/orders/checkout/",
            {"address_id": str(s["address"].id), "idempotency_key": "chk-smtp-1"},
            format="json",
        )
    assert checkout.status_code == 201

    # Cannot adjust on-hand stock below reserved quantity (4 reserved out of 10 on hand -> delta -7 fails)
    bad_adj = v1_client.post(
        "/api/v1/inventory/adjust/",
        {
            "product_id": str(s["p1"].id),
            "quantity_delta": -7,
            "movement_type": "adjustment",
            "reason": "Too low",
        },
        format="json",
        HTTP_X_TENANT_ID=str(s["tenant1"].id),
    )
    assert bad_adj.status_code == 400

    # Positive restock succeeds
    ok_adj = v1_client.post(
        "/api/v1/inventory/adjust/",
        {
            "product_id": str(s["p1"].id),
            "quantity_delta": 5,
            "movement_type": "restock",
            "reason": "New shipment",
        },
        format="json",
        HTTP_X_TENANT_ID=str(s["tenant1"].id),
    )
    assert ok_adj.status_code == 200
    assert ok_adj.data["data"]["quantity_on_hand"] == 15
    assert ok_adj.data["data"]["available_quantity"] == 11
