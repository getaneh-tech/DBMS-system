"""Phase 6 ReturnRequest and Refund models with duplicate-refund & inventory-restoration guards."""
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.orders.models import Order, OrderItem, SellerOrder
from apps.payments.models import Payment
from apps.tenants.models import Tenant


class ReturnReason(models.TextChoices):
    DAMAGED = "damaged", "Damaged on Arrival"
    WRONG_ITEM = "wrong_item", "Wrong Item Delivered"
    DEFECTIVE = "defective", "Defective Product"
    NOT_AS_DESCRIBED = "not_as_described", "Not as Described"
    CHANGED_MIND = "changed_mind", "Changed Mind"
    OTHER = "other", "Other"


class ReturnStatus(models.TextChoices):
    REQUESTED = "requested", "Return Requested"
    APPROVED = "approved", "Return Approved"
    REJECTED = "rejected", "Return Rejected"
    GOODS_RECEIVED = "goods_received", "Goods Received Back"
    REFUND_PENDING = "refund_pending", "Refund Pending"
    REFUND_COMPLETED = "refund_completed", "Refund Completed"
    REFUND_REJECTED = "refund_rejected", "Refund Rejected"


class RefundStatus(models.TextChoices):
    PENDING = "pending", "Refund Pending"
    COMPLETED = "completed", "Refund Completed"
    REJECTED = "rejected", "Refund Rejected"


class ReturnRequest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="return_requests",
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.PROTECT,
        related_name="return_requests",
    )
    seller_order = models.ForeignKey(
        SellerOrder,
        on_delete=models.PROTECT,
        related_name="return_requests",
    )
    order_item = models.ForeignKey(
        OrderItem,
        on_delete=models.PROTECT,
        related_name="return_requests",
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    reason = models.CharField(max_length=30, choices=ReturnReason.choices)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=24,
        choices=ReturnStatus.choices,
        default=ReturnStatus.REQUESTED,
        db_index=True,
    )
    seller_notes = models.CharField(max_length=500, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_returns",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)
    inventory_restored = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "returns_return_request"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "created_at"], name="idx_ret_cust_created"),
            models.Index(fields=["tenant", "status"], name="idx_ret_tenant_status"),
        ]


class Refund(models.Model):
    """Refund record linked 1:1 with a ReturnRequest to prevent duplicate refunds."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=32, unique=True, db_index=True)
    return_request = models.OneToOneField(
        ReturnRequest,
        on_delete=models.PROTECT,
        related_name="refund",
    )
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="refunds")
    payment = models.ForeignKey(
        Payment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="refunds",
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="refunds",
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    currency = models.CharField(max_length=3, default="ETB")
    status = models.CharField(
        max_length=20,
        choices=RefundStatus.choices,
        default=RefundStatus.PENDING,
        db_index=True,
    )
    idempotency_key = models.CharField(max_length=100, unique=True)
    provider_reference = models.CharField(max_length=120, blank=True)
    notes = models.CharField(max_length=500, blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_refunds",
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "returns_refund"
        ordering = ["-created_at"]
