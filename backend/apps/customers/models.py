"""Customer marketplace profile and saved shipping addresses (reuses accounts.User)."""
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from common.validators import validate_phone_number


class CustomerProfile(models.Model):
    """Marketplace preferences linked 1:1 to an existing User account."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_profile",
    )
    default_shipping_city = models.CharField(max_length=100, blank=True)
    preferred_currency = models.CharField(max_length=3, default="ETB")
    marketing_opt_in = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "customers_profile"

    def __str__(self) -> str:
        return f"CustomerProfile({self.user.email})"


class CustomerAddress(models.Model):
    """Customer-owned delivery/shipping address."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_addresses",
    )
    label = models.CharField(max_length=60, default="Home")
    recipient_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=20, validators=[validate_phone_number])
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100)
    subcity = models.CharField(max_length=100, blank=True)
    address_line = models.CharField(max_length=255)
    delivery_notes = models.CharField(max_length=255, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "customers_address"
        ordering = ["-is_default", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(is_default=True),
                name="uniq_default_address_per_user",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "is_default"], name="idx_custaddr_user_default"),
        ]

    def __str__(self) -> str:
        return f"{self.label}: {self.recipient_name} ({self.city})"
