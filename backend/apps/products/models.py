"""Phase 3 Product & ProductImage models (tenant-owned, Decimal pricing)."""
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.text import slugify

from apps.businesses.models import BusinessProfile, VerificationStatus
from apps.categories.models import ProductCategory
from apps.tenants.models import Tenant, TenantStatus
from common.validators import product_image_upload_path, validate_product_image


class ProductStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    ARCHIVED = "archived", "Archived"


class Product(models.Model):
    """Tenant-owned product listing for business operations and marketplace discovery."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="products",
    )
    business = models.ForeignKey(
        BusinessProfile,
        on_delete=models.CASCADE,
        related_name="products",
    )
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=220, db_index=True)
    sku = models.CharField(max_length=80, blank=True, db_index=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        db_index=True,
    )
    discounted_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    currency = models.CharField(max_length=3, default="ETB")
    stock_quantity = models.PositiveIntegerField(default=0)
    is_tracked = models.BooleanField(default=True)
    min_order_quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    max_order_quantity = models.PositiveIntegerField(null=True, blank=True)
    attributes = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20,
        choices=ProductStatus.choices,
        default=ProductStatus.DRAFT,
        db_index=True,
    )
    is_visible = models.BooleanField(default=True, db_index=True)
    is_moderated_hidden = models.BooleanField(default=False, db_index=True)
    moderation_notes = models.TextField(blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products_product"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "slug"],
                name="uniq_product_tenant_slug",
            ),
            models.UniqueConstraint(
                fields=["tenant", "sku"],
                condition=~Q(sku=""),
                name="uniq_product_tenant_sku",
            ),
        ]
        indexes = [
            models.Index(
                fields=["status", "is_visible", "is_moderated_hidden", "created_at"],
                name="idx_prod_public_listing",
            ),
            models.Index(fields=["tenant", "status"], name="idx_prod_tenant_status"),
            models.Index(fields=["category", "status"], name="idx_prod_cat_status"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.business.display_name})"

    def clean(self) -> None:
        super().clean()
        if self.business_id and self.tenant_id and self.business.tenant_id != self.tenant_id:
            raise ValidationError({"business": ["Business profile does not match product tenant."]})
        if self.discounted_price is not None and self.discounted_price >= self.price:
            raise ValidationError(
                {"discounted_price": ["Discounted price must be strictly less than regular price."]}
            )
        if (
            self.max_order_quantity is not None
            and self.max_order_quantity < self.min_order_quantity
        ):
            raise ValidationError(
                {"max_order_quantity": ["Maximum quantity cannot be less than minimum quantity."]}
            )

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "product"
            candidate = base
            idx = 1
            while Product.objects.filter(tenant_id=self.tenant_id, slug=candidate).exclude(pk=self.pk).exists():
                idx += 1
                candidate = f"{base}-{idx}"
            self.slug = candidate
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def effective_price(self) -> Decimal:
        if self.discounted_price is not None and self.discounted_price < self.price:
            return self.discounted_price
        return self.price

    @property
    def is_available_for_purchase(self) -> bool:
        """True only when product, category, business, and stock allow purchase."""
        in_stock = (not self.is_tracked) or self.stock_quantity > 0
        return (
            self.status == ProductStatus.PUBLISHED
            and self.is_visible
            and not self.is_moderated_hidden
            and self.category.is_active
            and self.category.is_visible
            and self.business.verification_status == VerificationStatus.APPROVED
            and self.tenant.status == TenantStatus.ACTIVE
            and in_stock
        )


class ProductImage(models.Model):
    """Product gallery image owned by the product's tenant."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="product_images",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(
        upload_to=product_image_upload_path,
        validators=[validate_product_image],
    )
    alt_text = models.CharField(max_length=160, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "products_product_image"
        ordering = ["-is_primary", "sort_order", "created_at"]
        indexes = [
            models.Index(fields=["product", "sort_order"], name="idx_prodimg_prod_sort"),
        ]

    def __str__(self) -> str:
        return f"Image for {self.product.name}"
