"""Phase 2 tests: employee invitations, acceptance, branch/role assignments, suspension, isolation."""
from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.audit.models import AuditLog
from apps.businesses.models import Branch, BusinessCategory
from apps.employees.models import BusinessInvitation, InvitationStatus
from apps.employees.services import create_invitation
from apps.permissions.models import Role
from apps.tenants.models import BusinessMembership, MembershipStatus
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def owner_business(active_customer, seeded_pbac):
    cat = BusinessCategory.objects.first()
    client = auth_client_for_user(active_customer)
    resp = client.post(
        "/api/v1/businesses/register/",
        {
            "category": str(cat.id),
            "legal_name": "Mercato Mart PLC",
            "display_name": "Mercato Mart",
            "business_type": "plc",
            "contact_email": "owner@mercatomart.et",
            "contact_phone": "+251911555666",
            "city": "Addis Ababa",
            "submit_now": False,
        },
        format="json",
    )
    assert resp.status_code == 201
    return {
        "owner": active_customer,
        "tenant_id": resp.json()["data"]["tenant_id"],
        "business_id": resp.json()["data"]["id"],
    }


@pytest.mark.django_db
class TestPhase2Employees:
    def test_invite_accept_assign_branch_and_suspend_employee_lifecycle(
        self, owner_business, other_customer, seeded_pbac
    ):
        owner_client = auth_client_for_user(owner_business["owner"])
        tid = owner_business["tenant_id"]
        staff_role = Role.objects.get(slug="business-staff")
        main_branch = Branch.objects.get(tenant_id=tid, is_primary=True)

        # Create invitation via service so we have the raw token (email also sent)
        invitation, raw_token = create_invitation(
            actor=owner_business["owner"],
            tenant=main_branch.tenant,
            email=other_customer.email,
            role=staff_role,
            branch=main_branch,
        )
        assert invitation.status == InvitationStatus.PENDING
        assert invitation.token_hash != raw_token
        assert len(mail.outbox) >= 1

        # Wrong user cannot accept someone else's invitation
        wrong_user = create_user_account(
            email="intruder@example.com",
            password=STRONG_PASSWORD,
            account_status=AccountStatus.ACTIVE,
        )
        assert auth_client_for_user(wrong_user).post(
            "/api/v1/employees/invitations/accept/",
            {"token": raw_token},
            format="json",
        ).status_code == 403

        # Correct user accepts invitation
        emp_client = auth_client_for_user(other_customer)
        accept_resp = emp_client.post(
            "/api/v1/employees/invitations/accept/",
            {"token": raw_token},
            format="json",
        )
        assert accept_resp.status_code == 200
        emp_membership_id = accept_resp.json()["data"]["id"]

        # Token cannot be reused
        assert emp_client.post(
            "/api/v1/employees/invitations/accept/",
            {"token": raw_token},
            format="json",
        ).status_code == 400

        # Staff user can view business dashboard/profile, but CANNOT invite or suspend employees
        assert emp_client.get("/api/v1/businesses/current/", HTTP_X_TENANT_ID=tid).status_code == 200
        assert emp_client.post(
            "/api/v1/employees/invitations/",
            {"email": "new@example.com", "role": str(staff_role.id)},
            format="json",
            HTTP_X_TENANT_ID=tid,
        ).status_code == 403

        # Owner updates employee metadata
        patch_resp = owner_client.patch(
            f"/api/v1/employees/{emp_membership_id}/",
            {"job_title": "Sales Associate", "employee_code": "EMP-001"},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["data"]["employee_code"] == "EMP-001"

        # Owner suspends employee -> employee loses access immediately
        suspend_resp = owner_client.post(
            f"/api/v1/employees/{emp_membership_id}/status/",
            {"status": "suspended"},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert suspend_resp.status_code == 200
        assert emp_client.get("/api/v1/businesses/current/", HTTP_X_TENANT_ID=tid).status_code == 403
        assert AuditLog.objects.filter(
            action="employee.membership_suspended", tenant_id=tid
        ).exists()

    def test_cannot_invite_with_platform_role_or_cross_tenant_branch(
        self, owner_business, tenant_pair, seeded_pbac
    ):
        owner_client = auth_client_for_user(owner_business["owner"])
        tid = owner_business["tenant_id"]
        platform_role = Role.objects.get(slug="platform-super-admin")
        staff_role = Role.objects.get(slug="business-staff")

        # Cannot invite using a platform-level role
        bad_role = owner_client.post(
            "/api/v1/employees/invitations/",
            {"email": "evil@example.com", "role": str(platform_role.id)},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert bad_role.status_code == 403

        # Create a branch belonging to another business tenant
        other_branch = Branch.objects.create(
            tenant=tenant_pair["tenant_a"],
            business=owner_business_dummy_profile(tenant_pair["owner_a"], tenant_pair["tenant_a"]),
            name="Other Store",
            code="OTH-1",
            is_primary=True,
        )
        bad_branch = owner_client.post(
            "/api/v1/employees/invitations/",
            {
                "email": "staff@example.com",
                "role": str(staff_role.id),
                "branch": str(other_branch.id),
            },
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert bad_branch.status_code == 400

    def test_expired_invitation_is_rejected_and_owner_cannot_self_suspend(
        self, owner_business, other_customer, seeded_pbac
    ):
        main_branch = Branch.objects.get(tenant_id=owner_business["tenant_id"], is_primary=True)
        staff_role = Role.objects.get(slug="business-staff")
        inv, raw_token = create_invitation(
            actor=owner_business["owner"],
            tenant=main_branch.tenant,
            email=other_customer.email,
            role=staff_role,
        )
        BusinessInvitation.objects.filter(pk=inv.pk).update(
            expires_at=timezone.now() - timedelta(minutes=5)
        )
        resp = auth_client_for_user(other_customer).post(
            "/api/v1/employees/invitations/accept/",
            {"token": raw_token},
            format="json",
        )
        assert resp.status_code == 400
        inv.refresh_from_db()
        assert inv.status == InvitationStatus.EXPIRED

        # Owner cannot suspend own membership
        owner_membership = BusinessMembership.objects.get(
            user=owner_business["owner"], tenant=main_branch.tenant
        )
        self_susp = auth_client_for_user(owner_business["owner"]).post(
            f"/api/v1/employees/{owner_membership.id}/status/",
            {"status": MembershipStatus.SUSPENDED},
            format="json",
            HTTP_X_TENANT_ID=owner_business["tenant_id"],
        )
        assert self_susp.status_code == 400


def owner_business_dummy_profile(owner, tenant):
    from apps.businesses.models import BusinessProfile

    cat = BusinessCategory.objects.first()
    return BusinessProfile.objects.create(
        tenant=tenant,
        owner=owner,
        category=cat,
        legal_name=f"{tenant.name} PLC",
        display_name=tenant.name,
        contact_email="a@example.com",
        contact_phone="+251911000111",
    )
