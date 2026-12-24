"""Multi-tenant foundation models: Tenant and BusinessMembership."""
import uuid

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class TenantStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"
    INACTIVE = "inactive", "Inactive"


class MembershipStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    INVITED = "invited", "Invited"
    SUSPENDED = "suspended", "Suspended"
    REVOKED = "revoked", "Revoked"


class Tenant(models.Model):
    """Represents an independent business tenant operating on the platform."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=180, db_index=True)
    slug = models.SlugField(max_length=200, unique=True, db_index=True)
    status = models.CharField(
        max_length=24,
        choices=TenantStatus.choices,
        default=TenantStatus.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_tenant"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="idx_tenant_status_created"),
        ]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "tenant"
            self.slug = f"{base_slug}-{str(self.id)[:8]}"
        super().save(*args, **kwargs)


class BusinessMembership(models.Model):
    """Connects a user to a business tenant with an explicit membership status."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tenant_memberships",
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    status = models.CharField(
        max_length=24,
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_membership"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "tenant"],
                name="uniq_tenant_user_membership",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "status"], name="idx_membership_user_status"),
            models.Index(fields=["tenant", "status"], name="idx_membership_tenant_status"),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} @ {self.tenant.name} ({self.status})"

    @property
    def is_active_membership(self) -> bool:
        return self.status == MembershipStatus.ACTIVE and self.tenant.status == TenantStatus.ACTIVE
