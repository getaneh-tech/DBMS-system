"""Phase 2 Business Management models: categories, profiles, verification, docs, branches."""
import uuid

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.db.models import Q
from django.utils.text import slugify

from apps.tenants.models import Tenant, TenantStatus
from common.validators import (
    business_logo_upload_path,
    validate_phone_number,
    validate_profile_image,
    validate_verification_document,
    verification_document_upload_path,
)

private_document_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


class VerificationStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Submitted"
    UNDER_REVIEW = "under_review", "Under Review"
    MORE_INFO_REQUIRED = "more_info_required", "More Information Required"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    SUSPENDED = "suspended", "Suspended"


class DocumentType(models.TextChoices):
    BUSINESS_LICENSE = "business_license", "Business License"
    TIN_CERTIFICATE = "tin_certificate", "TIN Certificate"
    OWNER_ID = "owner_id", "Owner National ID / Passport"
    TAX_CLEARANCE = "tax_clearance", "Tax Clearance"
    OTHER = "other", "Other Supporting Document"


class DocumentStatus(models.TextChoices):
    PENDING = "pending", "Pending Review"
    VERIFIED = "verified", "Verified"
    REJECTED = "rejected", "Rejected"


class BusinessCategory(models.Model):
    """Platform-managed business category (distinct from Phase 3 product categories)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, db_index=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "businesses_category"
        ordering = ["name"]
        verbose_name_plural = "Business categories"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name) or f"cat-{str(self.id)[:8]}"
        super().save(*args, **kwargs)


class BusinessProfile(models.Model):
    """Tenant-owned business registration, verification state, and profile."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.OneToOneField(
        Tenant,
        on_delete=models.CASCADE,
        related_name="business_profile",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_businesses",
    )
    category = models.ForeignKey(
        BusinessCategory,
        on_delete=models.PROTECT,
        related_name="businesses",
    )
    legal_name = models.CharField(max_length=200)
    display_name = models.CharField(max_length=180, db_index=True)
    description = models.TextField(blank=True)
    business_type = models.CharField(max_length=80, blank=True, default="sole_proprietorship")
    registration_number = models.CharField(max_length=100, blank=True, db_index=True)
    tax_id = models.CharField(max_length=60, blank=True, db_index=True)
    contact_email = models.EmailField(max_length=254)
    contact_phone = models.CharField(max_length=20, validators=[validate_phone_number])
    website = models.URLField(max_length=255, blank=True)
    country_code = models.CharField(max_length=2, default="ET")
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True, db_index=True)
    address_line = models.CharField(max_length=255, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    logo = models.ImageField(
        upload_to=business_logo_upload_path,
        blank=True,
        null=True,
        validators=[validate_profile_image],
    )
    opening_hours = models.JSONField(default=dict, blank=True)
    return_policy = models.TextField(blank=True)
    verification_status = models.CharField(
        max_length=32,
        choices=VerificationStatus.choices,
        default=VerificationStatus.DRAFT,
        db_index=True,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_businesses",
    )
    decision_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "businesses_profile"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["verification_status", "created_at"], name="idx_biz_status_created"),
            models.Index(fields=["category", "verification_status"], name="idx_biz_cat_status"),
        ]

    def __str__(self) -> str:
        return f"{self.display_name} ({self.verification_status})"

    @property
    def is_marketplace_eligible(self) -> bool:
        """Only approved businesses with an active tenant may publish to the marketplace."""
        return (
            self.verification_status == VerificationStatus.APPROVED
            and self.tenant.status == TenantStatus.ACTIVE
        )


class BusinessVerificationDocument(models.Model):
    """Private verification evidence stored outside public MEDIA_ROOT."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="verification_documents",
    )
    business = models.ForeignKey(
        BusinessProfile,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    document_type = models.CharField(
        max_length=40,
        choices=DocumentType.choices,
        db_index=True,
    )
    file = models.FileField(
        storage=private_document_storage,
        upload_to=verification_document_upload_path,
        validators=[validate_verification_document],
    )
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=120, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=DocumentStatus.choices,
        default=DocumentStatus.PENDING,
        db_index=True,
    )
    review_notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_business_documents",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "businesses_verification_document"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"], name="idx_bizdoc_tenant_status"),
        ]

    def __str__(self) -> str:
        return f"{self.business.display_name} — {self.document_type}"


class BusinessVerificationHistory(models.Model):
    """Immutable append-only status transition history for business verification."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="verification_history",
    )
    business = models.ForeignKey(
        BusinessProfile,
        on_delete=models.CASCADE,
        related_name="verification_history",
    )
    from_status = models.CharField(max_length=32, blank=True)
    to_status = models.CharField(max_length=32, choices=VerificationStatus.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="business_verification_actions",
    )
    actor_email = models.EmailField(max_length=254, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "businesses_verification_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["business", "created_at"], name="idx_bizhist_biz_created"),
        ]

    def __str__(self) -> str:
        return f"{self.business.display_name}: {self.from_status or 'NEW'} -> {self.to_status}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("Verification history records are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("Verification history records cannot be deleted.")


class Branch(models.Model):
    """Physical store, warehouse, or operating branch owned by a business tenant."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="branches",
    )
    business = models.ForeignKey(
        BusinessProfile,
        on_delete=models.CASCADE,
        related_name="branches",
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=40)
    phone_number = models.CharField(max_length=20, blank=True, validators=[validate_phone_number])
    email = models.EmailField(max_length=254, blank=True)
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True, db_index=True)
    address_line = models.CharField(max_length=255, blank=True)
    opening_hours = models.JSONField(default=dict, blank=True)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "businesses_branch"
        ordering = ["-is_primary", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "code"],
                name="uniq_branch_tenant_code",
            ),
            models.UniqueConstraint(
                fields=["tenant"],
                condition=Q(is_primary=True),
                name="uniq_primary_branch_per_tenant",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "is_active"], name="idx_branch_tenant_active"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"
