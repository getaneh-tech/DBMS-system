"""Services for customer favorites, verified-purchase reviews, and complaints."""
import secrets

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import log_event
from apps.engagement.models import Complaint, ComplaintStatus, Favorite, ProductReview
from apps.notifications.models import NotificationType
from apps.notifications.services import schedule_notification
from apps.orders.models import OrderItem, SellerOrderStatus
from apps.products.models import Product


def add_favorite(*, user, product: Product) -> tuple[Favorite, bool]:
    if not product.is_available_for_purchase and product.status != "published":
        raise ValidationError({"product": "Only published products can be saved to favorites."})
    fav, created = Favorite.objects.get_or_create(user=user, product=product)
    return fav, created


@transaction.atomic
def create_product_review(
    *,
    user,
    product: Product,
    rating: int,
    title: str = "",
    comment: str = "",
) -> ProductReview:
    """Enforce eligible-purchase verification and prevent duplicate reviews per (user, product)."""
    if ProductReview.objects.filter(user=user, product=product).exists():
        raise ValidationError({"product": "You have already reviewed this product."})

    eligible = OrderItem.objects.filter(
        product=product,
        seller_order__order__customer=user,
    ).exclude(
        seller_order__status__in=[SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED]
    ).exists()
    if not eligible:
        raise PermissionDenied(
            "Only customers who have purchased this product can leave a review."
        )

    try:
        review = ProductReview.objects.create(
            user=user,
            product=product,
            rating=rating,
            title=(title or "").strip()[:140],
            comment=(comment or "").strip(),
            is_verified_purchase=True,
        )
    except IntegrityError as exc:
        raise ValidationError({"product": "You have already reviewed this product."}) from exc

    log_event(
        action="review.created",
        resource_type="product_review",
        resource_id=str(review.id),
        actor=user,
        tenant=product.tenant,
        metadata={"product_id": str(product.id), "rating": rating},
    )
    return review


@transaction.atomic
def moderate_review(
    *,
    review: ProductReview,
    hide: bool,
    reason: str,
    actor,
) -> ProductReview:
    review.is_moderated_hidden = hide
    review.moderation_reason = (reason or "")[:255]
    review.save(update_fields=["is_moderated_hidden", "moderation_reason", "updated_at"])
    log_event(
        action="review.moderated",
        resource_type="product_review",
        resource_id=str(review.id),
        actor=actor,
        tenant=review.product.tenant,
        metadata={"hidden": hide, "reason": review.moderation_reason},
    )
    return review


@transaction.atomic
def submit_complaint(
    *,
    customer,
    category: str,
    subject: str,
    description: str,
    seller_order=None,
) -> Complaint:
    if seller_order is not None and seller_order.order.customer_id != customer.id:
        raise PermissionDenied("You can only file complaints on your own orders.")

    ref = f"CMP-{timezone.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    complaint = Complaint.objects.create(
        reference_number=ref,
        customer=customer,
        tenant=seller_order.tenant if seller_order else None,
        seller_order=seller_order,
        category=category,
        subject=subject.strip()[:180],
        description=description.strip(),
    )
    log_event(
        action="complaint.created",
        resource_type="complaint",
        resource_id=str(complaint.id),
        actor=customer,
        tenant=complaint.tenant,
        metadata={"reference_number": complaint.reference_number, "category": category},
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=customer.id,
            notification_type=NotificationType.COMPLAINT_UPDATED,
            title=f"Complaint {complaint.reference_number} received",
            body=f"Your complaint '{complaint.subject}' has been logged.",
            reference_type="complaint",
            reference_id=str(complaint.id),
            dedupe_key=f"complaint-created-{complaint.id}",
            send_email=False,
        )
    )
    return complaint


@transaction.atomic
def seller_respond_to_complaint(
    *,
    complaint: Complaint,
    response_text: str,
    actor,
) -> Complaint:
    locked = Complaint.objects.select_for_update(of=("self",)).get(id=complaint.id)
    if locked.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
        raise ValidationError({"status": "Complaint is already closed."})
    locked.seller_response = response_text.strip()
    locked.status = ComplaintStatus.SELLER_RESPONDED
    locked.save(update_fields=["seller_response", "status", "updated_at"])

    log_event(
        action="complaint.seller_responded",
        resource_type="complaint",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={"reference_number": locked.reference_number},
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=locked.customer_id,
            notification_type=NotificationType.COMPLAINT_UPDATED,
            title=f"Seller responded to {locked.reference_number}",
            body="The seller has posted a response to your complaint.",
            reference_type="complaint",
            reference_id=str(locked.id),
            dedupe_key=f"complaint-seller-resp-{locked.id}-{locked.updated_at.timestamp()}",
            send_email=False,
        )
    )
    return locked


@transaction.atomic
def admin_resolve_complaint(
    *,
    complaint: Complaint,
    new_status: str,
    resolution_notes: str,
    actor,
) -> Complaint:
    locked = Complaint.objects.select_for_update(of=("self",)).get(id=complaint.id)
    if new_status not in (
        ComplaintStatus.UNDER_REVIEW,
        ComplaintStatus.RESOLVED,
        ComplaintStatus.CLOSED,
    ):
        raise ValidationError({"status": "Invalid complaint resolution status."})
    locked.status = new_status
    locked.resolution_notes = (resolution_notes or "").strip()
    if new_status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
        locked.resolved_by = actor
        locked.resolved_at = timezone.now()
    locked.save()

    log_event(
        action=f"complaint.{new_status}",
        resource_type="complaint",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={"reference_number": locked.reference_number, "status": new_status},
    )
    transaction.on_commit(
        lambda: schedule_notification(
            user_id=locked.customer_id,
            notification_type=NotificationType.COMPLAINT_UPDATED,
            title=f"Complaint {locked.reference_number} is {new_status}",
            body=f"Your complaint status was updated to {new_status}.",
            reference_type="complaint",
            reference_id=str(locked.id),
            dedupe_key=f"complaint-status-{locked.id}-{new_status}",
            send_email=False,
        )
    )
    return locked
