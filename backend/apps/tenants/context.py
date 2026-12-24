"""Server-side tenant context resolution and queryset scoping helpers."""
import uuid

from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.tenants.models import BusinessMembership, MembershipStatus, Tenant, TenantStatus

TENANT_HEADER = "HTTP_X_TENANT_ID"


def _parse_tenant_uuid(raw_id) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw_id).strip())
    except (ValueError, TypeError) as exc:
        raise ValidationError({"tenant_id": ["Invalid tenant identifier format."]}) from exc


def extract_requested_tenant_id(request, explicit_tenant_id=None) -> uuid.UUID | None:
    """Extract an untrusted tenant identifier candidate from header/param."""
    raw = explicit_tenant_id or request.META.get(TENANT_HEADER)
    if not raw:
        return None
    return _parse_tenant_uuid(raw)


def resolve_tenant_context(
    request,
    *,
    tenant_id=None,
    required: bool = False,
    allow_platform_bypass: bool = False,
) -> Tenant | None:
    """
    Resolve and authorize the active Tenant from authenticated membership.

    Never trusts a client-supplied tenant ID without verifying active membership
    (or an explicit platform-level permission when `allow_platform_bypass=True`).
    """
    cached = getattr(request, "_resolved_tenant", None)
    requested_id = extract_requested_tenant_id(request, tenant_id)
    if cached is not None and (requested_id is None or cached.id == requested_id):
        return cached

    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or not user.can_authenticate():
        if required:
            raise PermissionDenied("Authentication is required to access tenant resources.")
        return None

    if requested_id is None:
        if required:
            raise ValidationError({"tenant_id": ["An active tenant context (X-Tenant-ID) is required."]})
        return None

    membership = (
        BusinessMembership.objects.select_related("tenant")
        .filter(
            user=user,
            tenant_id=requested_id,
            status=MembershipStatus.ACTIVE,
            tenant__status=TenantStatus.ACTIVE,
        )
        .first()
    )
    if membership is not None:
        request._resolved_tenant = membership.tenant
        return membership.tenant

    if allow_platform_bypass:
        from apps.permissions.services import has_permission

        if has_permission(user, "tenants.manage", tenant_id=None):
            tenant = Tenant.objects.filter(id=requested_id).first()
            if tenant is not None:
                request._resolved_tenant = tenant
                return tenant

    raise PermissionDenied("You do not have active membership for the requested business tenant.")


def scope_queryset_to_tenant(queryset, tenant: Tenant, field_name: str = "tenant"):
    """Enforce strict tenant-scoped database filtering."""
    return queryset.filter(**{field_name: tenant})


class TenantScopedMixin:
    """Mixin for tenant-scoped models or future tenant-owned resources."""

    def assert_tenant_match(self, tenant: Tenant) -> None:
        if getattr(self, "tenant_id", None) != tenant.id:
            raise PermissionDenied("Cross-tenant object access is forbidden.")
