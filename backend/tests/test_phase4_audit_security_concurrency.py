"""Phase 4 independent audit tests: concurrency, PBAC employee restrictions, and tampering resistance."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.db import close_old_connections, connections

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.cart.models import Cart, CartItem
from apps.categories.models import ProductCategory
from apps.customers.models import CustomerAddress
from apps.inventory.models import StockBalance
from apps.inventory.services import release_or_restore_reservation
from apps.orders.models import Order, SellerOrder, SellerOrderStatus
from apps.permissions.models import UserRoleAssignment
from apps.products.models import Product, ProductStatus
from apps.tenants.models import BusinessMembership, MembershipStatus
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.mark.django_db(transaction=True)
def test_concurrent_checkouts_prevent_overselling_and_negative_stock(seeded_pbac):
    """Two concurrent checkouts for 3 units each against stock=4 must allow only 1 to succeed."""
    owner = create_user_account(
        email="conc_owner@example.com",
        password=STRONG_PASSWORD,
        first_name="Conc",
        last_name="Owner",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    c1 = create_user_account(
        email="conc_c1@example.com",
        password=STRONG_PASSWORD,
        first_name="Cust",
        last_name="One",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    c2 = create_user_account(
        email="conc_c2@example.com",
        password=STRONG_PASSWORD,
        first_name="Cust",
        last_name="Two",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(user=c1, role=seeded_pbac["customer"], tenant=None)
    UserRoleAssignment.objects.create(user=c2, role=seeded_pbac["customer"], tenant=None)

    tenant, _ = create_tenant_with_member(name="Conc Vendor", owner=owner)
    UserRoleAssignment.objects.create(user=owner, role=seeded_pbac["business-owner"], tenant=tenant)
    biz = BusinessProfile.objects.create(
        tenant=tenant,
        owner=owner,
        category=BusinessCategory.objects.first(),
        legal_name="Conc Vendor PLC",
        display_name="Conc Vendor",
        contact_email="conc@example.et",
        contact_phone="+251911445566",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    product = Product.objects.create(
        tenant=tenant,
        business=biz,
        category=ProductCategory.objects.first(),
        name="Limited Router",
        slug="limited-router",
        sku="LR-4",
        price=Decimal("1000.00"),
        stock_quantity=4,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )

    addr1 = CustomerAddress.objects.create(
        user=c1,
        label="Home",
        recipient_name="Cust One",
        phone_number="+251911000101",
        city="Addis Ababa",
        address_line="Bole 1",
        is_default=True,
    )
    addr2 = CustomerAddress.objects.create(
        user=c2,
        label="Home",
        recipient_name="Cust Two",
        phone_number="+251911000102",
        city="Addis Ababa",
        address_line="Bole 2",
        is_default=True,
    )

    cart1 = Cart.objects.create(user=c1)
    CartItem.objects.create(cart=cart1, product=product, tenant=tenant, quantity=3)
    cart2 = Cart.objects.create(user=c2)
    CartItem.objects.create(cart=cart2, product=product, tenant=tenant, quantity=3)

    def _run_checkout(user, addr_id, key):
        close_old_connections()
        try:
            client = auth_client_for_user(user)
            return client.post(
                "/api/v1/orders/checkout/",
                {"address_id": str(addr_id), "idempotency_key": key},
                format="json",
            ).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_run_checkout, c1, addr1.id, "conc-k1")
        f2 = pool.submit(_run_checkout, c2, addr2.id, "conc-k2")
        statuses = sorted([f1.result(), f2.result()])

    assert statuses == [201, 400]
    product.refresh_from_db()
    assert product.stock_quantity == 1
    bal = StockBalance.objects.get(product=product)
    assert bal.quantity_on_hand == 4
    assert bal.reserved_quantity == 3
    assert bal.available_quantity == 1
    assert Order.objects.count() == 1


@pytest.mark.django_db
def test_employee_pbac_boundaries_tampering_and_duplicate_restoration(seeded_pbac, active_customer):
    """Verify staff cannot mutate orders/inventory/deliveries, tampered totals are ignored, and restore is idempotent."""
    owner = create_user_account(
        email="pbac_owner@example.com",
        password=STRONG_PASSWORD,
        first_name="Owner",
        last_name="One",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    staff = create_user_account(
        email="pbac_staff@example.com",
        password=STRONG_PASSWORD,
        first_name="Staff",
        last_name="One",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    tenant, _ = create_tenant_with_member(name="PBAC Shop", owner=owner)
    BusinessMembership.objects.create(tenant=tenant, user=staff, status=MembershipStatus.ACTIVE)
    UserRoleAssignment.objects.create(user=owner, role=seeded_pbac["business-owner"], tenant=tenant)
    UserRoleAssignment.objects.create(user=staff, role=seeded_pbac["business-staff"], tenant=tenant)

    biz = BusinessProfile.objects.create(
        tenant=tenant,
        owner=owner,
        category=BusinessCategory.objects.first(),
        legal_name="PBAC Shop PLC",
        display_name="PBAC Shop",
        contact_email="pbac@example.et",
        contact_phone="+251911667788",
        city="Addis Ababa",
        verification_status=VerificationStatus.APPROVED,
    )
    product = Product.objects.create(
        tenant=tenant,
        business=biz,
        category=ProductCategory.objects.first(),
        name="Server-Priced Item",
        slug="server-priced-item",
        sku="SPI-1",
        price=Decimal("500.00"),
        stock_quantity=5,
        status=ProductStatus.PUBLISHED,
        is_visible=True,
    )
    addr = CustomerAddress.objects.create(
        user=active_customer,
        label="Home",
        recipient_name="Selam",
        phone_number="+251911000111",
        city="Addis Ababa",
        address_line="Piassa",
        is_default=True,
    )
    cart = Cart.objects.create(user=active_customer)
    CartItem.objects.create(cart=cart, product=product, tenant=tenant, quantity=2)

    cust_client = auth_client_for_user(active_customer)
    # Client attempts to tamper with price/total in checkout payload -> server ignores it
    chk = cust_client.post(
        "/api/v1/orders/checkout/",
        {
            "address_id": str(addr.id),
            "idempotency_key": "tamper-1",
            "total_amount": "0.01",
            "unit_price": "0.01",
        },
        format="json",
    )
    assert chk.status_code == 201
    assert chk.data["data"]["total_amount"] == "1000.00"
    seller_order_id = chk.data["data"]["seller_orders"][0]["id"]

    # business-staff can view orders & inventory, but CANNOT transition orders, adjust stock, or assign shipments
    staff_client = auth_client_for_user(staff)
    assert (
        staff_client.get("/api/v1/orders/business/", HTTP_X_TENANT_ID=str(tenant.id)).status_code
        == 200
    )
    assert (
        staff_client.get("/api/v1/inventory/balances/", HTTP_X_TENANT_ID=str(tenant.id)).status_code
        == 200
    )
    assert (
        staff_client.post(
            f"/api/v1/orders/business/{seller_order_id}/transition/",
            {"status": "confirmed"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 403
    )
    assert (
        staff_client.post(
            "/api/v1/inventory/adjust/",
            {"product_id": str(product.id), "quantity_delta": 5, "movement_type": "restock"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 403
    )
    assert (
        staff_client.post(
            f"/api/v1/deliveries/business/shipments/{seller_order_id}/assign/",
            {"status": "assigned"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 403
    )

    # Duplicate reservation release/restore does not double-restore stock
    sub = SellerOrder.objects.get(id=seller_order_id)
    res = sub.items.first().reservation
    release_or_restore_reservation(res, reason="First cancel", actor=active_customer)
    release_or_restore_reservation(res, reason="Duplicate cancel", actor=active_customer)
    product.refresh_from_db()
    assert product.stock_quantity == 5

    # Customer cannot cancel a shipped/delivered order
    sub.status = SellerOrderStatus.SHIPPED
    sub.save(update_fields=["status"])
    bad_cancel = cust_client.post(
        f"/api/v1/orders/my/vendor-orders/{seller_order_id}/cancel/",
        {"reason": "Too late"},
        format="json",
    )
    assert bad_cancel.status_code == 400
