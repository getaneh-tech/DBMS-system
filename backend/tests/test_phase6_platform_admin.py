"""Phase 6 backend tests: Platform Analytics, Settings, Disputes, User Suspension, and PBAC enforcement."""
from decimal import Decimal

import pytest

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.orders.models import Order, OrderPaymentStatus
from apps.permissions.models import UserRoleAssignment
from apps.platform.models import DisputeStatus, PlatformDispute
from apps.tenants.services import create_tenant_with_member
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def phase6_setup(seeded_pbac):
    admin = create_user_account(
        email="p6_admin@example.et",
        password=STRONG_PASSWORD,
        first_name="Platform",
        last_name="Admin",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(
        user=admin, role=seeded_pbac["platform-admin"], tenant=None
    )

    super_admin = create_user_account(
        email="p6_super@example.et",
        password=STRONG_PASSWORD,
        first_name="Super",
        last_name="Admin",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(
        user=super_admin, role=seeded_pbac["platform-super-admin"], tenant=None
    )

    vendor = create_user_account(
        email="p6_vendor@example.et",
        password=STRONG_PASSWORD,
        first_name="Vendor",
        last_name="User",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    tenant, _ = create_tenant_with_member(name="P6 Vendor", owner=vendor)
    UserRoleAssignment.objects.create(
        user=vendor, role=seeded_pbac["business-owner"], tenant=tenant
    )
    return {
        "admin": admin,
        "super_admin": super_admin,
        "vendor": vendor,
        "tenant": tenant,
    }


@pytest.mark.django_db
def test_platform_analytics_and_csv_export(phase6_setup, active_customer):
    s = phase6_setup
    Order.objects.create(
        order_number="ORD-P6-1",
        customer=active_customer,
        payment_status=OrderPaymentStatus.PAID,
        subtotal_amount=Decimal("1200.00"),
        total_amount=Decimal("1200.00"),
        shipping_snapshot={"recipient_name": "Selam", "phone_number": "+251911000111", "city": "Addis", "address_line": "Bole"},
    )

    adm_client = auth_client_for_user(s["admin"])
    resp = adm_client.get("/api/v1/platform/analytics/")
    assert resp.status_code == 200
    assert resp.data["data"]["marketplace"]["paid_gmv"] == "1200.00"
    assert resp.data["data"]["marketplace"]["paid_orders"] == 1
    assert resp.data["data"]["users"]["total"] >= 4

    csv_resp = adm_client.get("/api/v1/platform/analytics/export/")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp["Content-Type"]
    assert "paid_gmv,1200.00" in csv_resp.content.decode()


@pytest.mark.django_db
def test_platform_settings_and_dispute_lifecycle_with_pbac(
    phase6_setup, active_customer, seeded_pbac
):
    s = phase6_setup
    adm_client = auth_client_for_user(s["admin"])
    cust_client = auth_client_for_user(active_customer)
    vend_client = auth_client_for_user(s["vendor"])

    # Customers & vendors cannot access platform analytics or update settings
    assert cust_client.get("/api/v1/platform/analytics/").status_code == 403
    assert vend_client.get("/api/v1/platform/analytics/").status_code == 403
    assert (
        cust_client.patch(
            "/api/v1/platform/settings/",
            {"platform_name": "Hacked"},
            format="json",
        ).status_code
        == 403
    )

    # Platform admin updates settings
    upd = adm_client.patch(
        "/api/v1/platform/settings/",
        {"platform_name": "EthioDBMS", "default_tax_rate_percent": "15.00"},
        format="json",
    )
    assert upd.status_code == 200
    assert upd.data["data"]["platform_name"] == "EthioDBMS"

    # Platform admin opens and resolves a dispute; non-admin roles are rejected with 403/401
    from rest_framework.test import APIClient

    anon_client = APIClient()
    assert (
        anon_client.post(
            "/api/v1/platform/disputes/",
            {"subject": "Anon", "description": "Blocked"},
            format="json",
        ).status_code
        == 401
    )
    assert (
        cust_client.post(
            "/api/v1/platform/disputes/",
            {"subject": "Cust", "description": "Blocked"},
            format="json",
        ).status_code
        == 403
    )
    assert (
        vend_client.post(
            "/api/v1/platform/disputes/",
            {"subject": "Vend", "description": "Blocked"},
            format="json",
        ).status_code
        == 403
    )

    staff = create_user_account(
        email="p6_staff@example.et",
        password=STRONG_PASSWORD,
        first_name="Staff",
        last_name="User",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    from apps.tenants.models import BusinessMembership, MembershipStatus

    BusinessMembership.objects.create(
        tenant=s["tenant"], user=staff, status=MembershipStatus.ACTIVE
    )
    UserRoleAssignment.objects.create(
        user=staff, role=seeded_pbac["business-staff"], tenant=s["tenant"]
    )
    staff_client = auth_client_for_user(staff)
    assert (
        staff_client.post(
            "/api/v1/platform/disputes/",
            {"subject": "Staff", "description": "Blocked"},
            format="json",
        ).status_code
        == 403
    )

    dsp = adm_client.post(
        "/api/v1/platform/disputes/",
        {
            "tenant_id": str(s["tenant"].id),
            "subject": "Damaged package",
            "description": "Item arrived with broken seal.",
        },
        format="json",
    )
    assert dsp.status_code == 201
    dispute_id = dsp.data["data"]["id"]

    # Business owner cannot escalate themselves to platform-admin or read global audit logs
    assert (
        vend_client.post(
            "/api/v1/permissions/assignments/roles/",
            {
                "user_id": str(s["vendor"].id),
                "role_id": str(seeded_pbac["platform-admin"].id),
            },
            format="json",
            HTTP_X_TENANT_ID=str(s["tenant"].id),
        ).status_code
        in (400, 403)
    )
    assert vend_client.get("/api/v1/audit/").status_code == 400
    assert vend_client.get("/api/v1/users/").status_code == 403

    assert cust_client.get("/api/v1/platform/disputes/").status_code == 403
    assert (
        cust_client.post(
            f"/api/v1/platform/disputes/{dispute_id}/resolve/",
            {"status": "resolved"},
            format="json",
        ).status_code
        == 403
    )

    res = adm_client.post(
        f"/api/v1/platform/disputes/{dispute_id}/resolve/",
        {"status": "resolved", "resolution_notes": "Issued resolution guidance."},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["data"]["status"] == DisputeStatus.RESOLVED
    assert PlatformDispute.objects.get(id=dispute_id).resolved_by_id == s["admin"].id

    # Re-resolving a finalized dispute fails
    again = adm_client.post(
        f"/api/v1/platform/disputes/{dispute_id}/resolve/",
        {"status": "dismissed"},
        format="json",
    )
    assert again.status_code == 400
