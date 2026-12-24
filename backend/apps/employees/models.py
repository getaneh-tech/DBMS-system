"""Phase 2 Employee Management & Invitation models (tenant-scoped)."""
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.businesses.models import Branch
from apps.permissions.models import Role
from apps.tenants.models import BusinessMembership, Tenant


class InvitationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    ACCEPTED = "accepted", "Accepted"
    REVOKED = "revoked", "Revoked"
    EXPIRED = "expired", "Expired"


class BusinessInvitation(models.Model):
    """Single-use hashed invitation to join a business tenant with a specific tenant role."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="employee_invitations",
    )
    email = models.EmailField(max_length=254, db_index=True)
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name="employee_invitations",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_invitations",
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        db_index=True,
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_invitations",
    )
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accepted_invitations",
    )
    expires_at = models.DateTimeField(db_index=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "employees_invitation"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"], name="idx_inv_tenant_status"),
            models.Index(fields=["email", "status"], name="idx_inv_email_status"),
        ]

    def __str__(self) -> str:
        return f"Invite {self.email} -> {self.tenant.name} ({self.status})"

    @property
    def is_usable(self) -> bool:
        return self.status == InvitationStatus.PENDING and timezone.now() < self.expires_at


class EmployeeProfile(models.Model):
    """Tenant-specific employee metadata extending BusinessMembership."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="employees",
    )
    membership = models.OneToOneField(
        BusinessMembership,
        on_delete=models.CASCADE,
        related_name="employee_profile",
    )
    job_title = models.CharField(max_length=120, blank=True)
    employee_code = models.CharField(max_length=40, blank=True)
    primary_branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="primary_employees",
    )
    branches = models.ManyToManyField(
        Branch,
        blank=True,
        related_name="assigned_employees",
    )
    hired_at = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "employees_profile"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee_code"],
                condition=~Q(employee_code=""),
                name="uniq_employee_code_per_tenant",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "primary_branch"], name="idx_emp_tenant_branch"),
        ]

    def __str__(self) -> str:
        return f"{self.membership.user.email} @ {self.tenant.name}"
