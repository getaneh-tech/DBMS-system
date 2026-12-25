"""Phase 4 Notification model for customer and business transaction events."""
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.tenants.models import Tenant


class NotificationType(models.TextChoices):
    ORDER_PLACED = "order_placed", "Order Placed"
    ORDER_STATUS_CHANGED = "order_status_changed", "Order Status Changed"
    ORDER_CANCELLED = "order_cancelled", "Order Cancelled"
    PAYMENT_CONFIRMED = "payment_confirmed", "Payment Confirmed"
    DELIVERY_UPDATED = "delivery_updated", "Delivery Updated"
    RETURN_UPDATED = "return_updated", "Return Updated"
    REFUND_UPDATED = "refund_updated", "Refund Updated"
    COMPLAINT_UPDATED = "complaint_updated", "Complaint Updated"


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    notification_type = models.CharField(
        max_length=40,
        choices=NotificationType.choices,
        db_index=True,
    )
    title = models.CharField(max_length=160)
    body = models.TextField()
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.CharField(max_length=64, blank=True)
    dedupe_key = models.CharField(max_length=120, blank=True, default="", db_index=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "notifications_notification"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "dedupe_key"],
                condition=~Q(dedupe_key=""),
                name="uniq_notif_user_dedupe_key",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "is_read", "created_at"], name="idx_notif_user_read"),
        ]
