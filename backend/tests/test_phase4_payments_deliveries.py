"""Phase 4 backend tests: payment initiation, HMAC webhooks, platform confirmation, and deliveries."""
import json
from decimal import Decimal

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.cart.models import Cart, CartItem
from apps.categories.models import ProductCategory
from apps.customers.models import CustomerAddress
from apps.deliveries.models import FulfillmentType
from apps.orders.models import OrderPaymentStatus, SellerOrderStatus
from apps.payments.adapters import sign_webhook_payload
from apps.payments.models import PaymentStatus, PaymentWebhookEvent
from apps.permissions.models import UserRoleAssignment
from apps.products.models import Product, ProductStatus
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def payment_delivery_setup(active_customer, seeded_pbac):
    vendor_user = create_user_account(
        email="payvendor@example.com",
        password=STRONG_PASSWORD,
        first_name="Mekdes",
        last_name="Alemu",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    admin_user = create_user_account(
        email="payadmin@example.com",
        password=STRONG_PASSWORD,
        first_name="Platform",
        last_name="Admin",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(
        user=admin_user, role=seeded_pbac["platform-admin"], tenant=None
    )

    tenant, _ = create_tenant_with_member(name="Addis Mart", owner=vendor_user)
    UserRoleAssignment.objects.create(
        user=vendor_user, role=seeded_pbac["business-owner"], tenant=tenant
    )
    biz = BusinessProfile.objects.create(
        tenant=tenant,
        owner=vendor_user,
        category=BusinessCategory.objects.first(),
        legal_name="Addis Mart PLC",
        display_name="Addis Mart",
        contact_email="mart@example.et",
        contact_phone="+251911334455",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    product = Product.objects.create(
        tenant=tenant,
        business=biz,
        category=ProductCategory.objects.first(),
        name="Ethiopian Yirgacheffe 1kg",
        slug="yirgacheffe-1kg",
        sku="COF-1KG",
        price=Decimal("850.00"),
        stock_quantity=20,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    address = CustomerAddress.objects.create(
        user=active_customer,
        label="Office",
        recipient_name="Selam Tadesse",
        phone_number="+251911000111",
        city="Addis Ababa",
        address_line="Kazanchis",
        is_default=True,
    )
    return {
        "customer": active_customer,
        "vendor": vendor_user,
        "admin": admin_user,
        "tenant": tenant,
        "product": product,
        "address": address,
    }


@pytest.mark.django_db
def test_delivery_option_checkout_fee_and_shipment_tracking(payment_delivery_setup):
    s = payment_delivery_setup
    v_client = auth_client_for_user(s["vendor"])
    c_client = auth_client_for_user(s["customer"])

    # Vendor creates a delivery option
    opt_resp = v_client.post(
        "/api/v1/deliveries/business/options/",
        {
            "name": "Express Addis Courier",
            "fulfillment_type": FulfillmentType.SELLER_DELIVERY,
            "fee": "150.00",
            "estimated_days_min": 1,
            "estimated_days_max": 2,
        },
        format="json",
        HTTP_X_TENANT_ID=str(s["tenant"].id),
    )
    assert opt_resp.status_code == 201
    option_id = opt_resp.data["data"]["id"]

    # Checkout using that delivery option
    cart = Cart.objects.create(user=s["customer"])
    CartItem.objects.create(cart=cart, product=s["product"], tenant=s["tenant"], quantity=2)

    chk = c_client.post(
        "/api/v1/orders/checkout/",
        {
            "address_id": str(s["address"].id),
            "idempotency_key": "deliv-chk-1",
            "delivery_selections": {str(s["tenant"].id): option_id},
        },
        format="json",
    )
    assert chk.status_code == 201
    assert chk.data["data"]["subtotal_amount"] == "1700.00"
    assert chk.data["data"]["delivery_fee_total"] == "150.00"
    assert chk.data["data"]["total_amount"] == "1850.00"

    seller_order_id = chk.data["data"]["seller_orders"][0]["id"]

    # Vendor updates shipment tracking
    track = v_client.post(
        f"/api/v1/deliveries/business/shipments/{seller_order_id}/assign/",
        {
            "status": "in_transit",
            "tracking_number": "ET-TRK-990",
            "driver_name": "Dawit",
            "location": "Bole Hub",
            "notes": "Dispatched with courier",
        },
        format="json",
        HTTP_X_TENANT_ID=str(s["tenant"].id),
    )
    assert track.status_code == 200
    assert track.data["data"]["tracking_number"] == "ET-TRK-990"
    assert len(track.data["data"]["events"]) == 2


@pytest.mark.django_db
def test_payment_initiation_hmac_webhook_and_admin_confirmation(payment_delivery_setup):
    s = payment_delivery_setup
    c_client = auth_client_for_user(s["customer"])
    a_client = auth_client_for_user(s["admin"])

    cart = Cart.objects.create(user=s["customer"])
    CartItem.objects.create(cart=cart, product=s["product"], tenant=s["tenant"], quantity=1)
    chk = c_client.post(
        "/api/v1/orders/checkout/",
        {"address_id": str(s["address"].id), "idempotency_key": "pay-chk-1"},
        format="json",
    )
    assert chk.status_code == 201
    order_id = chk.data["data"]["id"]

    # Initiate gateway adapter payment (must remain pending, never paid)
    init = c_client.post(
        "/api/v1/payments/initiate/",
        {
            "order_id": order_id,
            "provider": "provider_sandbox",
            "idempotency_key": "pay-init-1",
        },
        format="json",
    )
    assert init.status_code == 201
    assert init.data["data"]["status"] == PaymentStatus.PENDING
    provider_ref = init.data["data"]["provider_reference"]

    # Invalid webhook signature is rejected
    bad_payload = {
        "event_id": "evt-bad-1",
        "provider_reference": provider_ref,
        "status": "succeeded",
    }
    bad_wh = c_client.post(
        "/api/v1/payments/webhook/provider_sandbox/",
        data=json.dumps(bad_payload, separators=(",", ":"), sort_keys=True),
        content_type="application/json",
        HTTP_X_PAYMENT_SIGNATURE="deadbeef",
    )
    assert bad_wh.status_code == 403
    assert PaymentWebhookEvent.objects.get(event_id="evt-bad-1").signature_valid is False

    # Valid HMAC-signed webhook marks payment succeeded, order paid, and confirms seller order
    good_payload = {
        "event_id": "evt-good-1",
        "provider_reference": provider_ref,
        "status": "succeeded",
    }
    sig = sign_webhook_payload(good_payload)
    raw = json.dumps(good_payload, separators=(",", ":"), sort_keys=True)
    good_wh = c_client.post(
        "/api/v1/payments/webhook/provider_sandbox/",
        data=raw,
        content_type="application/json",
        HTTP_X_PAYMENT_SIGNATURE=sig,
    )
    assert good_wh.status_code == 200
    assert good_wh.data["data"]["duplicate"] is False

    # Duplicate event_id is safely deduplicated
    dup_wh = c_client.post(
        "/api/v1/payments/webhook/provider_sandbox/",
        data=raw,
        content_type="application/json",
        HTTP_X_PAYMENT_SIGNATURE=sig,
    )
    assert dup_wh.status_code == 200
    assert dup_wh.data["data"]["duplicate"] is True

    order_resp = c_client.get(f"/api/v1/orders/my/{order_id}/")
    assert order_resp.data["data"]["payment_status"] == OrderPaymentStatus.PAID
    assert order_resp.data["data"]["seller_orders"][0]["status"] == SellerOrderStatus.CONFIRMED

    # Customer cannot call platform payment confirmation
    assert (
        c_client.post(f"/api/v1/payments/platform/{init.data['data']['id']}/confirm/").status_code
        == 403
    )
    # Platform admin can view platform orders & payments
    assert a_client.get("/api/v1/orders/platform/").status_code == 200
    assert a_client.get("/api/v1/payments/platform/").status_code == 200
