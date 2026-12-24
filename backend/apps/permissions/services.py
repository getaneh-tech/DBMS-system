"""Centralized Permission-Based Access Control (PBAC) services."""
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import log_event
from apps.permissions.models import (
    DirectUserPermission,
    Permission,
    PermissionEffect,
    PermissionScope,
    Role,
    RolePermission,
    UserRoleAssignment,
)
from apps.tenants.models import BusinessMembership, MembershipStatus, TenantStatus


def _is_active_member(user, tenant_id) -> bool:
    return BusinessMembership.objects.filter(
        user=user,
        tenant_id=tenant_id,
        status=MembershipStatus.ACTIVE,
        tenant__status=TenantStatus.ACTIVE,
    ).exists()


def get_effective_permissions(user, tenant_id=None) -> set[str]:
    """
    Calculate a user's effective permission codes for platform or a specific tenant.

    - Suspended/inactive/anonymous users always have zero permissions.
    - Explicit DENY overrides ALLOW from both role assignments and direct grants.
    - Tenant-scoped permissions require an active BusinessMembership for `tenant_id`.
    """
    if user is None or not user.is_authenticated or not user.can_authenticate():
        return set()

    if tenant_id is not None:
        if not _is_active_member(user, tenant_id):
            return set()
        role_qs = UserRoleAssignment.objects.filter(
            user=user,
            tenant_id=tenant_id,
            is_active=True,
        ).values_list("role_id", flat=True)
        direct_qs = DirectUserPermission.objects.select_related("permission").filter(
            user=user,
            tenant_id=tenant_id,
        )
    else:
        role_qs = UserRoleAssignment.objects.filter(
            user=user,
            tenant__isnull=True,
            is_active=True,
        ).values_list("role_id", flat=True)
        direct_qs = DirectUserPermission.objects.select_related("permission").filter(
            user=user,
            tenant__isnull=True,
        )

    granted: set[str] = set(
        RolePermission.objects.filter(role_id__in=role_qs).values_list(
            "permission__code", flat=True
        )
    )
    denied: set[str] = set()

    for direct in direct_qs:
        if direct.effect == PermissionEffect.DENY:
            denied.add(direct.permission.code)
        else:
            granted.add(direct.permission.code)

    return granted - denied


def has_permission(user, permission_code: str, tenant_id=None) -> bool:
    """Return True if the user effectively holds `permission_code` in the given scope."""
    if user is None or not user.is_authenticated or not user.can_authenticate():
        return False
    return permission_code in get_effective_permissions(user, tenant_id=tenant_id)


def has_any_permission(user, permission_codes: list[str] | tuple[str, ...], tenant_id=None) -> bool:
    effective = get_effective_permissions(user, tenant_id=tenant_id)
    return any(code in effective for code in permission_codes)


def _assert_can_manage_scope(actor, tenant=None) -> None:
    """Ensure actor holds `permissions.assign` in the requested scope (or platform-wide)."""
    if has_permission(actor, "permissions.assign", tenant_id=None):
        return
    if tenant is not None and has_permission(actor, "permissions.assign", tenant_id=tenant.id):
        return
    raise PermissionDenied("You are not authorized to assign permissions in this scope.")


@transaction.atomic
def assign_role_to_user(*, actor, target_user, role: Role, tenant=None, request=None) -> UserRoleAssignment:
    """Assign a role while preventing privilege escalation."""
    _assert_can_manage_scope(actor, tenant=tenant)

    if tenant is not None and role.scope == PermissionScope.PLATFORM:
        raise PermissionDenied("Platform-level roles cannot be assigned within a tenant scope.")

    # Actors without platform-wide roles.manage cannot grant permissions they do not possess.
    if not has_permission(actor, "roles.manage", tenant_id=None):
        role_perms = set(role.permissions.values_list("code", flat=True))
        actor_perms = get_effective_permissions(actor, tenant_id=tenant.id if tenant else None)
        missing = role_perms - actor_perms
        if missing:
            raise PermissionDenied(
                "You cannot assign a role containing permissions you do not hold."
            )

    if tenant is not None and not _is_active_member(target_user, tenant.id):
        raise ValidationError({"user": ["Target user does not have an active membership in this tenant."]})

    assignment, _created = UserRoleAssignment.objects.update_or_create(
        user=target_user,
        role=role,
        tenant=tenant,
        defaults={"is_active": True, "assigned_by": actor},
    )
    log_event(
        action="permission.role_assigned",
        resource_type="user_role_assignment",
        resource_id=str(assignment.id),
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={"target_user_id": str(target_user.id), "role_slug": role.slug},
        request=request,
    )
    return assignment


@transaction.atomic
def assign_direct_permission(
    *,
    actor,
    target_user,
    permission: Permission,
    effect: str = PermissionEffect.ALLOW,
    tenant=None,
    request=None,
) -> DirectUserPermission:
    """Assign or deny a direct permission while preventing privilege escalation."""
    _assert_can_manage_scope(actor, tenant=tenant)

    if effect == PermissionEffect.ALLOW and not has_permission(actor, "roles.manage", tenant_id=None):
        actor_has_it = has_permission(
            actor, permission.code, tenant_id=tenant.id if tenant else None
        )
        if not actor_has_it:
            raise PermissionDenied("You cannot grant a permission you do not hold.")

    if tenant is not None and not _is_active_member(target_user, tenant.id):
        raise ValidationError({"user": ["Target user does not have an active membership in this tenant."]})

    direct, _created = DirectUserPermission.objects.update_or_create(
        user=target_user,
        permission=permission,
        tenant=tenant,
        defaults={"effect": effect, "assigned_by": actor},
    )
    log_event(
        action="permission.direct_assigned",
        resource_type="direct_user_permission",
        resource_id=str(direct.id),
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={
            "target_user_id": str(target_user.id),
            "permission_code": permission.code,
            "effect": effect,
        },
        request=request,
    )
    return direct
