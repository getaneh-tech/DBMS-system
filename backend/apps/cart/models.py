"""Phase 3 Shopping Cart models (supports authenticated customers and guest sessions)."""
import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q

from apps.products.models import Product
from apps.tenants.models import Tenant


class Cart(models.Model):
    """Shopping cart owned by either a User or an HttpOnly guest cart token hash."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="shopping_cart",
    )
    guest_token_hash = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        unique=True,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cart_cart"
        constraints = [
            models.CheckConstraint(
                condition=Q(user__isnull=False) | Q(guest_token_hash__isnull=False),
                name="chk_cart_has_owner",
            ),
        ]

    def __str__(self) -> str:
        if self.user_id:
            return f"Cart(user={self.user.email})"
        return f"Cart(guest={self.id})"


class CartItem(models.Model):
    """Line item inside a Cart; never stores client-submitted prices."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cart_item"
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product"],
                name="uniq_cart_product",
            ),
        ]
        indexes = [
            models.Index(fields=["cart", "tenant"], name="idx_cartitem_cart_tenant"),
        ]

    def __str__(self) -> str:
        return f"{self.quantity} x {self.product.name}"
