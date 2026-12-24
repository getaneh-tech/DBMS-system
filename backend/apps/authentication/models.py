"""Authentication session, external identity, and one-time action token models."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class RefreshSession(models.Model):
    """Server-side representation of a refresh token using SHA-256 hash storage."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="refresh_sessions",
    )
    family_id = models.UUIDField(db_index=True)
    jti = models.UUIDField(unique=True, db_index=True)
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    replaced_by = models.OneToOneField(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replaces",
    )
    rotated_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True, db_index=True)
    revocation_reason = models.CharField(max_length=120, blank=True)
    expires_at = models.DateTimeField(db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "auth_refresh_session"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "revoked_at"], name="idx_session_user_revoked"),
            models.Index(fields=["family_id", "revoked_at"], name="idx_session_family_revoked"),
        ]

    def __str__(self) -> str:
        return f"Session {self.id} ({self.user.email})"

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None

    @property
    def is_active(self) -> bool:
        return not self.is_expired and not self.is_revoked and self.rotated_at is None


class ExternalProvider(models.TextChoices):
    GOOGLE = "google", "Google"


class ExternalIdentity(models.Model):
    """Links an external OAuth/OIDC identity to a local User account."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="external_identities",
    )
    provider = models.CharField(max_length=32, choices=ExternalProvider.choices, db_index=True)
    provider_subject = models.CharField(max_length=255)
    email = models.EmailField(max_length=254)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "auth_external_identity"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_subject"],
                name="uniq_external_provider_subject",
            ),
            models.UniqueConstraint(
                fields=["user", "provider"],
                name="uniq_external_user_provider",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provider}:{self.email}"


class ActionTokenPurpose(models.TextChoices):
    EMAIL_VERIFICATION = "email_verification", "Email Verification"
    PASSWORD_RESET = "password_reset", "Password Reset"


class ActionToken(models.Model):
    """Hashed single-use token for email verification and password resets."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="action_tokens",
    )
    purpose = models.CharField(max_length=32, choices=ActionTokenPurpose.choices, db_index=True)
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "auth_action_token"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.purpose} token for {self.user.email}"

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and timezone.now() < self.expires_at
