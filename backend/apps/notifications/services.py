"""Fault-tolerant notification dispatchers (never roll back committed transactions)."""
import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from apps.accounts.models import User
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


@shared_task(ignore_result=True)
def dispatch_notification_task(
    *,
    user_id: str,
    notification_type: str,
    title: str,
    body: str,
    tenant_id: str | None = None,
    reference_type: str = "",
    reference_id: str = "",
    dedupe_key: str = "",
    send_email: bool = True,
) -> None:
    """Create an in-app notification idempotently and optionally send an email safely."""
    try:
        user = User.objects.filter(id=user_id, is_active=True).first()
        if user is None:
            return
        clean_key = (dedupe_key or "").strip()[:120]
        if clean_key and Notification.objects.filter(user=user, dedupe_key=clean_key).exists():
            return
        Notification.objects.create(
            user=user,
            tenant_id=tenant_id,
            notification_type=notification_type,
            title=title[:160],
            body=body,
            reference_type=reference_type,
            reference_id=reference_id,
            dedupe_key=clean_key,
        )
        if send_email and user.email:
            send_mail(
                subject=title,
                message=body,
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@dbms.local"),
                recipient_list=[user.email],
                fail_silently=True,
            )
    except Exception:
        logger.exception("Notification dispatch failed for user_id=%s", user_id)


def schedule_notification(
    *,
    user_id,
    notification_type: str,
    title: str,
    body: str,
    tenant_id=None,
    reference_type: str = "",
    reference_id: str = "",
    dedupe_key: str = "",
    send_email: bool = True,
) -> None:
    """Schedule notification asynchronously when Celery broker is available, or inline safely."""
    payload = {
        "user_id": str(user_id),
        "notification_type": notification_type,
        "title": title,
        "body": body,
        "tenant_id": str(tenant_id) if tenant_id else None,
        "reference_type": reference_type,
        "reference_id": str(reference_id),
        "dedupe_key": dedupe_key,
        "send_email": send_email,
    }
    try:
        if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
            dispatch_notification_task(**payload)
        else:
            dispatch_notification_task.delay(**payload)
    except Exception:
        # Never allow broker unavailability to fail a committed checkout/order flow
        logger.warning("Celery broker unavailable; falling back to inline notification")
        dispatch_notification_task(**payload)
