"""Phase 6 Customer Experience tests: favorites, verified reviews, complaints, returns, refunds, and notifications."""
from decimal import Decimal

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.categories.models import ProductCategory
from apps.notifications.models import Notification, NotificationType
from apps.notifications.services import dispatch_notification_task
from apps.orders.models import Order, OrderItem, OrderPaymentStatus, SellerOrder, SellerOrderStatus
from apps.payments.models import Payment, PaymentProvider, PaymentStatus
from apps.permissions.models import UserRoleAssignment
from apps.products.models import Product, ProductStatus
from apps.returns.models import RefundStatus, ReturnStatus
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def cx_setup(active_customer, other_customer, seeded_pbac):
    vendor = create_user_account(
        email="cx_vendor@example.et",
        password=STRONG_PASSWORD,
        first_name="Vendor",
        last_name="One",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    other_vendor = create_user_account(
        email="cx_other_vendor@example.et",
        password=STRONG_PASSWORD,
        first_name="Other",
        last_name="Vendor",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    admin = create_user_account(
        email="cx_admin@example.et",
        password=STRONG_PASSWORD,
        first_name="Admin",
        last_name="One",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(
        user=admin, role=seeded_pbac["platform-admin"], tenant=None
    )

    t1, _ = create_tenant_with_member(name="CX Shop", owner=vendor)
    UserRoleAssignment.objects.create(user=vendor, role=seeded_pbac["business-owner"], tenant=t1)
    t2, _ = create_tenant_with_member(name="CX Other Shop", owner=other_vendor)
    UserRoleAssignment.objects.create(
        user=other_vendor, role=seeded_pbac["business-owner"], tenant=t2
    )

    biz = BusinessProfile.objects.create(
        tenant=t1,
        owner=vendor,
        category=BusinessCategory.objects.first(),
        legal_name="CX Shop PLC",
        display_name="CX Shop",
        contact_email="cx@ex.et",
        contact_phone="+251911223344",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    product = Product.objects.create(
        tenant=t1,
        business=biz,
        category=ProductCategory.objects.first(),
        name="Leather Bag",
        slug="leather-bag",
        sku="LB-1",
        price=Decimal("1500.00"),
        stock_quantity=5,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )

    order = Order.objects.create(
        order_number="ORD-CX-1",
        customer=active_customer,
        payment_status=OrderPaymentStatus.PAID,
        subtotal_amount=Decimal("3000.00"),
        total_amount=Decimal("3000.00"),
        shipping_snapshot={"recipient_name": "Selam", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )
    seller_order = SellerOrder.objects.create(
        order=order,
        order_number="ORD-CX-1-1",
        tenant=t1,
        business=biz,
        status=SellerOrderStatus.DELIVERED,
        subtotal_amount=Decimal("3000.00"),
        total_amount=Decimal("3000.00"),
    )
    order_item = OrderItem.objects.create(
        seller_order=seller_order,
        product=product,
        product_name=product.name,
        unit_price=Decimal("1500.00"),
        quantity=2,
        line_subtotal=Decimal("3000.00"),
    )
    Payment.objects.create(
        order=order,
        customer=active_customer,
        provider=PaymentProvider.PROVIDER_SANDBOX,
        amount=Decimal("3000.00"),
        status=PaymentStatus.SUCCEEDED,
        idempotency_key="cx-pay-1",
        provider_reference="GW-CX-1",
    )
    return {
        "customer": active_customer,
        "other_customer": other_customer,
        "vendor": vendor,
        "other_vendor": other_vendor,
        "admin": admin,
        "t1": t1,
        "t2": t2,
        "product": product,
        "seller_order": seller_order,
        "order_item": order_item,
    }


@pytest.mark.django_db
def test_favorites_and_verified_purchase_reviews(cx_setup):
    s = cx_setup
    c1 = auth_client_for_user(s["customer"])
    c2 = auth_client_for_user(s["other_customer"])
    adm = auth_client_for_user(s["admin"])

    # Favorites CRUD & ownership isolation
    add = c1.post(
        "/api/v1/engagement/favorites/",
        {"product_id": str(s["product"].id)},
        format="json",
    )
    assert add.status_code == 201
    assert len(c1.get("/api/v1/engagement/favorites/").data["data"]) == 1
    assert len(c2.get("/api/v1/engagement/favorites/").data["data"]) == 0
    assert (
        c1.delete(f"/api/v1/engagement/favorites/{s['product'].id}/").data["data"]["removed"]
        is True
    )

    # Non-buyer cannot review
    non_buyer = c2.post(
        f"/api/v1/engagement/products/{s['product'].id}/reviews/",
        {"rating": 5, "title": "Fake"},
        format="json",
    )
    assert non_buyer.status_code == 403

    # Verified buyer can review once; duplicate review rejected
    rev = c1.post(
        f"/api/v1/engagement/products/{s['product'].id}/reviews/",
        {"rating": 5, "title": "Great leather", "comment": "Sturdy bag."},
        format="json",
    )
    assert rev.status_code == 201
    review_id = rev.data["data"]["id"]

    dup = c1.post(
        f"/api/v1/engagement/products/{s['product'].id}/reviews/",
        {"rating": 4, "title": "Second"},
        format="json",
    )
    assert dup.status_code == 400

    # Moderation hides review from public list
    mod = adm.patch(
        f"/api/v1/engagement/reviews/{review_id}/moderate/",
        {"hide": True, "reason": "Spam"},
        format="json",
    )
    assert mod.status_code == 200
    public_list = c2.get(f"/api/v1/engagement/products/{s['product'].id}/reviews/")
    assert len(public_list.data["data"]) == 0


@pytest.mark.django_db
def test_complaints_returns_inventory_restoration_and_idempotent_refunds(cx_setup):
    s = cx_setup
    c1 = auth_client_for_user(s["customer"])
    c2 = auth_client_for_user(s["other_customer"])
    v1 = auth_client_for_user(s["vendor"])
    v2 = auth_client_for_user(s["other_vendor"])
    adm = auth_client_for_user(s["admin"])

    # Customer 2 cannot submit complaint on Customer 1's order
    assert (
        c2.post(
            "/api/v1/engagement/complaints/my/",
            {
                "seller_order_id": str(s["seller_order"].id),
                "category": "product_quality",
                "subject": "Hijack",
                "description": "Not mine",
            },
            format="json",
        ).status_code
        == 403
    )

    # Customer 1 submits complaint -> seller responds -> admin resolves
    cmp_resp = c1.post(
        "/api/v1/engagement/complaints/my/",
        {
            "seller_order_id": str(s["seller_order"].id),
            "category": "product_quality",
            "subject": "Scratched clasp",
            "description": "Minor scratch on arrival.",
        },
        format="json",
    )
    assert cmp_resp.status_code == 201
    comp_id = cmp_resp.data["data"]["id"]
    assert len(c2.get("/api/v1/engagement/complaints/my/").data["data"]) == 0

    assert (
        v2.post(
            f"/api/v1/engagement/complaints/business/{comp_id}/respond/",
            {"seller_response": "Wrong tenant"},
            format="json",
            HTTP_X_TENANT_ID=str(s["t2"].id),
        ).status_code
        == 404
    )
    assert (
        v1.post(
            f"/api/v1/engagement/complaints/business/{comp_id}/respond/",
            {"seller_response": "We will replace or refund."},
            format="json",
            HTTP_X_TENANT_ID=str(s["t1"].id),
        ).status_code
        == 200
    )
    assert (
        adm.post(
            f"/api/v1/engagement/complaints/platform/{comp_id}/resolve/",
            {"status": "resolved", "resolution_notes": "Agreed return."},
            format="json",
        ).status_code
        == 200
    )

    # Return eligibility: Customer 2 cannot request return on Customer 1's item
    assert (
        c2.post(
            "/api/v1/returns/my/",
            {"order_item_id": str(s["order_item"].id), "quantity": 1, "reason": "damaged"},
            format="json",
        ).status_code
        == 403
    )

    # Customer 1 requests return for 1 unit -> seller approves -> seller receives -> stock 5 -> 6
    ret = c1.post(
        "/api/v1/returns/my/",
        {"order_item_id": str(s["order_item"].id), "quantity": 1, "reason": "damaged"},
        format="json",
    )
    assert ret.status_code == 201
    ret_id = ret.data["data"]["id"]

    # Over-returning remaining quantity (2 - 1 = 1 remaining, requesting 2) fails
    over_ret = c1.post(
        "/api/v1/returns/my/",
        {"order_item_id": str(s["order_item"].id), "quantity": 2, "reason": "damaged"},
        format="json",
    )
    assert over_ret.status_code == 400

    assert (
        v1.post(
            f"/api/v1/returns/business/{ret_id}/review/",
            {"approve": True, "seller_notes": "Approved for return"},
            format="json",
            HTTP_X_TENANT_ID=str(s["t1"].id),
        ).status_code
        == 200
    )
    rec = v1.post(
        f"/api/v1/returns/business/{ret_id}/receive/",
        {"notes": "Received in good condition"},
        format="json",
        HTTP_X_TENANT_ID=str(s["t1"].id),
    )
    assert rec.status_code == 200
    assert rec.data["data"]["status"] == ReturnStatus.REFUND_PENDING
    assert rec.data["data"]["inventory_restored"] is True
    refund_id = rec.data["data"]["refund"]["id"]
    assert rec.data["data"]["refund"]["amount"] == "1500.00"
    assert rec.data["data"]["refund"]["status"] == RefundStatus.PENDING

    s["product"].refresh_from_db()
    assert s["product"].stock_quantity == 6

    # Customer cannot self-process refund
    assert (
        c1.post(
            f"/api/v1/returns/refunds/platform/{refund_id}/process/",
            {"complete": True},
            format="json",
        ).status_code
        == 403
    )

    # Admin completes refund; duplicate processing fails (400)
    proc = adm.post(
        f"/api/v1/returns/refunds/platform/{refund_id}/process/",
        {"complete": True, "provider_reference": "RFD-GW-1"},
        format="json",
    )
    assert proc.status_code == 200
    assert proc.data["data"]["status"] == RefundStatus.COMPLETED
    assert (
        adm.post(
            f"/api/v1/returns/refunds/platform/{refund_id}/process/",
            {"complete": True},
            format="json",
        ).status_code
        == 400
    )

    # Notification deduplication prevents duplicate rows for same dedupe_key
    dispatch_notification_task(
        user_id=str(s["customer"].id),
        notification_type=NotificationType.RETURN_UPDATED,
        title="Dedupe Test",
        body="Body",
        dedupe_key="same-key-1",
        send_email=False,
    )
    dispatch_notification_task(
        user_id=str(s["customer"].id),
        notification_type=NotificationType.RETURN_UPDATED,
        title="Dedupe Test",
        body="Body",
        dedupe_key="same-key-1",
        send_email=False,
    )
    assert Notification.objects.filter(user=s["customer"], dedupe_key="same-key-1").count() == 1
