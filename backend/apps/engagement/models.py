"""Phase 6 Customer Experience models: Favorite, ProductReview, and Complaint."""
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.orders.models import SellerOrder
from apps.products.models import Product
from apps.tenants.models import Tenant


class ComplaintCategory(models.TextChoices):
    PRODUCT_QUALITY = "product_quality", "Product Quality"
    DELIVERY_ISSUE = "delivery_issue", "Delivery Issue"
    PAYMENT_ISSUE = "payment_issue", "Payment Issue"
    SELLER_BEHAVIOR = "seller_behavior", "Seller Conduct"
    OTHER = "other", "Other"


class ComplaintStatus(models.TextChoices):
    OPEN = "open", "Open"
    SELLER_RESPONDED = "seller_responded", "Seller Responded"
    UNDER_REVIEW = "under_review", "Under Admin Review"
    RESOLVED = "resolved", "Resolved"
    CLOSED = "closed", "Closed"


class Favorite(models.Model):
    """Customer saved / wishlist product."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="favorited_by",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "engagement_favorite"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="uniq_favorite_user_product"),
        ]
        indexes = [
            models.Index(fields=["user", "created_at"], name="idx_fav_user_created"),
        ]


class ProductReview(models.Model):
    """Verified-purchase product review and 1–5 rating."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="product_reviews",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=140, blank=True)
    comment = models.TextField(blank=True)
    is_verified_purchase = models.BooleanField(default=True)
    is_moderated_hidden = models.BooleanField(default=False, db_index=True)
    moderation_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "engagement_product_review"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="uniq_review_user_product"),
        ]
        indexes = [
            models.Index(
                fields=["product", "is_moderated_hidden", "created_at"],
                name="idx_review_prod_vis",
            ),
        ]


class Complaint(models.Model):
    """Customer complaint ticket with seller response and admin mediation."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="complaints",
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints",
    )
    seller_order = models.ForeignKey(
        SellerOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints",
    )
    category = models.CharField(
        max_length=30,
        choices=ComplaintCategory.choices,
        default=ComplaintCategory.OTHER,
    )
    subject = models.CharField(max_length=180)
    description = models.TextField()
    status = models.CharField(
        max_length=24,
        choices=ComplaintStatus.choices,
        default=ComplaintStatus.OPEN,
        db_index=True,
    )
    seller_response = models.TextField(blank=True)
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_complaints",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "engagement_complaint"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "created_at"], name="idx_comp_cust_created"),
            models.Index(fields=["tenant", "status"], name="idx_comp_tenant_status"),
        ]
