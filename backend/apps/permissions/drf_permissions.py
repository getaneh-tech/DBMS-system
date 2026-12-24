"""Reusable DRF permission classes for PBAC and tenant-aware authorization."""
from rest_framework.permissions import BasePermission

from apps.permissions.services import has_permission
from apps.tenants.context import resolve_tenant_context


class IsActiveAuthenticated(BasePermission):
    """Require an authenticated user whose account is active and not suspended."""

    message = "Authentication with an active account is required."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        return bool(user and user.is_authenticated and user.can_authenticate())


def require_permission(
    permission_code: str,
    *,
    tenant_scoped: bool = False,
    allow_platform_override: bool = True,
):
    """
    Factory returning a DRF permission class checking `permission_code`.

    When `tenant_scoped=True`, resolves tenant context strictly from server-verified
    active membership (or allows platform-level permission if `allow_platform_override=True`).
    """

    class _PermissionCheck(BasePermission):
        message = f"Permission '{permission_code}' is required."

        def has_permission(self, request, view) -> bool:
            user = getattr(request, "user", None)
            if not user or not user.is_authenticated or not user.can_authenticate():
                return False

            if allow_platform_override and has_permission(user, permission_code, tenant_id=None):
                return True

            if tenant_scoped:
                tenant = resolve_tenant_context(request, required=True)
                return has_permission(user, permission_code, tenant_id=tenant.id)

            return has_permission(user, permission_code, tenant_id=None)

        def has_object_permission(self, request, view, obj) -> bool:
            user = getattr(request, "user", None)
            if not user or not user.is_authenticated or not user.can_authenticate():
                return False
            if allow_platform_override and has_permission(user, permission_code, tenant_id=None):
                return True
            obj_tenant_id = getattr(obj, "tenant_id", None)
            if obj_tenant_id is not None:
                return has_permission(user, permission_code, tenant_id=obj_tenant_id)
            return has_permission(user, permission_code, tenant_id=None)

    _PermissionCheck.__name__ = f"Require_{permission_code.replace('.', '_')}"
    return _PermissionCheck


class IsTenantMember(BasePermission):
    """Verify the request includes a valid X-Tenant-ID where the user has active membership."""

    message = "Active business tenant membership is required."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or not user.can_authenticate():
            return False
        resolve_tenant_context(request, required=True)
        return True

    def has_object_permission(self, request, view, obj) -> bool:
        tenant = resolve_tenant_context(request, required=True)
        obj_tenant_id = getattr(obj, "tenant_id", None)
        return obj_tenant_id == tenant.id
