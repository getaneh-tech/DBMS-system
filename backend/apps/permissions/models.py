"""Permission-Based Access Control (PBAC) models.

Roles are pure collections of permissions. Business logic always checks
permission codes (`resource.action`), never hardcoded role names.
"""
import uuid

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

PERMISSION_CODE_VALIDATOR = RegexValidator(
    regex=r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$",
    message="Permission code must follow the 'resource.action' format using lowercase letters, digits, and underscores.",
)


class PermissionScope(models.TextChoices):
    PLATFORM = "platform", "Platform"
    TENANT = "tenant", "Tenant"
    CUSTOMER = "customer", "Customer"


class PermissionEffect(models.TextChoices):
    ALLOW = "allow", "Allow"
    DENY = "deny", "Deny"


class Permission(models.Model):
    """Atomic capability formatted as `resource.action`."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(
        max_length=120,
        unique=True,
        db_index=True,
        validators=[PERMISSION_CODE_VALIDATOR],
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    scope = models.CharField(
        max_length=20,
        choices=PermissionScope.choices,
        default=PermissionScope.TENANT,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "permissions_permission"
        ordering = ["code"]

    def __str__(self) -> str:
        return self.code


class Role(models.Model):
    """Named collection of permissions."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    description = models.TextField(blank=True)
    scope = models.CharField(
        max_length=20,
        choices=PermissionScope.choices,
        default=PermissionScope.TENANT,
        db_index=True,
    )
    is_system = models.BooleanField(default=False)
    permissions = models.ManyToManyField(
        Permission,
        through="RolePermission",
        related_name="roles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "permissions_role"
        ordering = ["scope", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.scope})"


class RolePermission(models.Model):
    """Join model mapping a Role to a Permission."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "permissions_role_permission"
        constraints = [
            models.UniqueConstraint(
                fields=["role", "permission"],
                name="uniq_role_permission",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.role.slug} -> {self.permission.code}"


class UserRoleAssignment(models.Model):
    """Assigns a Role to a User globally (tenant=NULL) or scoped to a Tenant."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="role_assignments",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="user_assignments",
    )
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="role_assignments",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="role_assignments_granted",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "permissions_user_role_assignment"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "role", "tenant"],
                condition=Q(tenant__isnull=False),
                name="uniq_user_role_tenant",
            ),
            models.UniqueConstraint(
                fields=["user", "role"],
                condition=Q(tenant__isnull=True),
                name="uniq_user_role_global",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "tenant", "is_active"], name="idx_ura_user_tenant_active"),
        ]

    def __str__(self) -> str:
        scope = self.tenant.name if self.tenant_id else "GLOBAL"
        return f"{self.user.email} -> {self.role.slug} [{scope}]"


class DirectUserPermission(models.Model):
    """Grants or explicitly denies a single Permission directly to a User."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="direct_permissions",
    )
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name="direct_user_assignments",
    )
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="direct_permissions",
    )
    effect = models.CharField(
        max_length=10,
        choices=PermissionEffect.choices,
        default=PermissionEffect.ALLOW,
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="direct_permissions_granted",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "permissions_direct_user_permission"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "permission", "tenant"],
                condition=Q(tenant__isnull=False),
                name="uniq_direct_perm_user_tenant",
            ),
            models.UniqueConstraint(
                fields=["user", "permission"],
                condition=Q(tenant__isnull=True),
                name="uniq_direct_perm_user_global",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "tenant", "effect"], name="idx_dup_user_tenant_effect"),
        ]

    def __str__(self) -> str:
        scope = self.tenant.name if self.tenant_id else "GLOBAL"
        return f"{self.user.email}: {self.effect.upper()} {self.permission.code} [{scope}]"
