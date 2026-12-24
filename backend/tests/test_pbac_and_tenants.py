"""PBAC, multi-tenant isolation, privilege-escalation, and audit log tests."""
import pytest
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.db import IntegrityError

from apps.audit.models import AuditLog
from apps.audit.services import log_event
from apps.permissions.models import DirectUserPermission, Permission, PermissionEffect
from apps.permissions.services import get_effective_permissions, has_permission
from apps.tenants.models import BusinessMembership
from tests.conftest import auth_client_for_user


@pytest.mark.django_db
class TestPBACAndTenantIsolation:
    def test_duplicate_tenant_membership_prevented_by_db_constraint(self, tenant_pair):
        with pytest.raises(IntegrityError):
            BusinessMembership.objects.create(
                user=tenant_pair["owner_a"],
                tenant=tenant_pair["tenant_a"],
            )

    def test_business_owner_cannot_access_other_tenants_data(self, tenant_pair):
        client_a = auth_client_for_user(tenant_pair["owner_a"])
        tenant_a = tenant_pair["tenant_a"]
        tenant_b = tenant_pair["tenant_b"]

        # Own tenant succeeds
        assert client_a.get(f"/api/v1/tenants/{tenant_a.id}/").status_code == 200
        assert client_a.get(f"/api/v1/tenants/{tenant_a.id}/memberships/").status_code == 200

        # Other tenant is strictly forbidden
        assert client_a.get(f"/api/v1/tenants/{tenant_b.id}/").status_code == 403
        assert client_a.get(f"/api/v1/tenants/{tenant_b.id}/memberships/").status_code == 403
        assert client_a.patch(
            f"/api/v1/tenants/{tenant_b.id}/",
            {"name": "Hijacked Name"},
            format="json",
        ).status_code == 403

        # Spoofing X-Tenant-ID for audit logs is rejected
        audit_resp = client_a.get(
            "/api/v1/audit/",
            HTTP_X_TENANT_ID=str(tenant_b.id),
        )
        assert audit_resp.status_code == 403

    def test_direct_deny_overrides_role_permission(self, tenant_pair):
        owner_a = tenant_pair["owner_a"]
        tenant_a = tenant_pair["tenant_a"]
        assert has_permission(owner_a, "employees.view", tenant_id=tenant_a.id) is True

        perm = Permission.objects.get(code="employees.view")
        DirectUserPermission.objects.create(
            user=owner_a,
            permission=perm,
            tenant=tenant_a,
            effect=PermissionEffect.DENY,
        )
        assert has_permission(owner_a, "employees.view", tenant_id=tenant_a.id) is False

    def test_suspended_user_has_zero_effective_permissions(self, suspended_user):
        assert get_effective_permissions(suspended_user) == set()

    def test_unauthorized_user_cannot_assign_permissions_or_escalate(
        self, active_customer, other_customer, seeded_pbac, tenant_pair
    ):
        customer_client = auth_client_for_user(active_customer)
        resp = customer_client.post(
            "/api/v1/permissions/assignments/roles/",
            {
                "user_id": str(other_customer.id),
                "role_id": str(seeded_pbac["platform-super-admin"].id),
                "tenant_id": None,
            },
            format="json",
        )
        assert resp.status_code in (400, 403)

        # Business Owner A cannot assign a platform-level role containing permissions they don't hold
        owner_a_client = auth_client_for_user(tenant_pair["owner_a"])
        escalation = owner_a_client.post(
            "/api/v1/permissions/assignments/roles/",
            {
                "user_id": str(other_customer.id),
                "role_id": str(seeded_pbac["platform-super-admin"].id),
                "tenant_id": None,
            },
            format="json",
            HTTP_X_TENANT_ID=str(tenant_pair["tenant_a"].id),
        )
        assert escalation.status_code == 403

    def test_audit_log_is_immutable_and_redacts_secrets(self, active_customer):
        entry = log_event(
            action="test.security",
            resource_type="user",
            resource_id=str(active_customer.id),
            actor=active_customer,
            metadata={"password": "plaintext-secret", "refresh_token": "raw-jwt", "note": "safe"},
        )
        assert entry.metadata["password"] == "[REDACTED]"
        assert entry.metadata["refresh_token"] == "[REDACTED]"
        assert entry.metadata["note"] == "safe"

        with pytest.raises(DjangoPermissionDenied):
            entry.action = "tampered"
            entry.save()

        with pytest.raises(DjangoPermissionDenied):
            entry.delete()

        assert AuditLog.objects.filter(id=entry.id).exists()
