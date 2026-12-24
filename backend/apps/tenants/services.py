"""Tenant and membership services."""
from django.db import transaction

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.tenants.models import BusinessMembership, MembershipStatus, Tenant, TenantStatus


def get_user_memberships(user: User, active_only: bool = True):
    qs = BusinessMembership.objects.select_related("tenant").filter(user=user)
    if active_only:
        qs = qs.filter(status=MembershipStatus.ACTIVE, tenant__status=TenantStatus.ACTIVE)
    return qs


def user_has_active_membership(user: User, tenant_id) -> bool:
    if not user or not user.is_authenticated or not user.can_authenticate():
        return False
    return BusinessMembership.objects.filter(
        user=user,
        tenant_id=tenant_id,
        status=MembershipStatus.ACTIVE,
        tenant__status=TenantStatus.ACTIVE,
    ).exists()


@transaction.atomic
def create_tenant_with_member(
    *,
    name: str,
    owner: User,
    actor: User | None = None,
    status: str = TenantStatus.ACTIVE,
    request=None,
) -> tuple[Tenant, BusinessMembership]:
    """Foundational service for creating a tenant and its initial membership."""
    tenant = Tenant.objects.create(name=name.strip(), status=status)
    membership = BusinessMembership.objects.create(
        user=owner,
        tenant=tenant,
        status=MembershipStatus.ACTIVE,
    )
    log_event(
        action="tenant.created",
        resource_type="tenant",
        resource_id=str(tenant.id),
        actor=actor or owner,
        tenant=tenant,
        outcome="success",
        metadata={"tenant_name": tenant.name},
        request=request,
    )
    return tenant, membership


@transaction.atomic
def update_tenant(*, actor: User, tenant: Tenant, data: dict, request=None) -> Tenant:
    updated_fields: list[str] = []
    for field in ("name", "status"):
        if field in data:
            val = data[field]
            setattr(tenant, field, val.strip() if isinstance(val, str) else val)
            updated_fields.append(field)
    if updated_fields:
        updated_fields.append("updated_at")
        tenant.save(update_fields=updated_fields)
        log_event(
            action="tenant.updated",
            resource_type="tenant",
            resource_id=str(tenant.id),
            actor=actor,
            tenant=tenant,
            outcome="success",
            metadata={"updated_fields": [f for f in updated_fields if f != "updated_at"]},
            request=request,
        )
    return tenant
