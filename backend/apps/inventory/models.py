"""Phase 4 Inventory models: StockBalance, StockMovement ledger, and StockReservation."""
import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q

from apps.businesses.models import Branch
from apps.products.models import Product
from apps.tenants.models import Tenant


class StockMovementType(models.TextChoices):
    RESTOCK = "restock", "Restock"
    SALE = "sale", "Sale"
    ADJUSTMENT = "adjustment", "Manual Adjustment"
    RESERVATION = "reservation", "Order Reservation"
    RELEASE = "release", "Reservation Release"
    CANCELLATION_RESTORE = "cancellation_restore", "Cancellation Restore"


class ReservationStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    COMMITTED = "committed", "Committed"
    RELEASED = "released", "Released"
    EXPIRED = "expired", "Expired"


class StockBalance(models.Model):
    """Authoritative stock balance per product and optional branch within a tenant."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="stock_balances")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock_balances")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="stock_balances",
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory_stock_balance"
        ordering = ["product__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "branch"],
                condition=Q(branch__isnull=False),
                name="uniq_stock_balance_product_branch",
            ),
            models.UniqueConstraint(
                fields=["product"],
                condition=Q(branch__isnull=True),
                name="uniq_stock_balance_product_default",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "product"], name="idx_inv_bal_tenant_prod"),
        ]

    @property
    def available_quantity(self) -> int:
        return max(0, self.quantity_on_hand - self.reserved_quantity)

    def __str__(self) -> str:
        branch_label = self.branch.code if self.branch else "DEFAULT"
        return f"{self.product.name} [{branch_label}]: on_hand={self.quantity_on_hand}, reserved={self.reserved_quantity}"


class StockMovement(models.Model):
    """Immutable inventory ledger entry recording every stock change."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="stock_movements")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock_movements")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    movement_type = models.CharField(
        max_length=30,
        choices=StockMovementType.choices,
        db_index=True,
    )
    quantity_delta = models.IntegerField()
    balance_after = models.PositiveIntegerField()
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.CharField(max_length=64, blank=True, db_index=True)
    reason = models.CharField(max_length=255, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "inventory_stock_movement"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "product", "created_at"], name="idx_inv_mov_tenant_prod"),
        ]


class StockReservation(models.Model):
    """Transactional stock reservation tied to an order/checkout."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="stock_reservations")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock_reservations")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_reservations",
    )
    order_reference = models.CharField(max_length=64, db_index=True)
    seller_order_id = models.UUIDField(null=True, blank=True, db_index=True)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(
        max_length=20,
        choices=ReservationStatus.choices,
        default=ReservationStatus.ACTIVE,
        db_index=True,
    )
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory_stock_reservation"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["order_reference", "status"], name="idx_inv_res_order_status"),
        ]
