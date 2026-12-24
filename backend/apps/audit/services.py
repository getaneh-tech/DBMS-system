"""Centralized audit logging service with sensitive-field redaction."""
from typing import Any

from apps.audit.models import AuditLog, AuditOutcome

REDACTED_KEY_FRAGMENTS = (
    "password",
    "token",
    "secret",
    "cookie",
    "authorization",
    "credential",
    "cvv",
    "card_number",
    "api_key",
)


def sanitize_metadata(data: dict[str, Any] | None) -> dict[str, Any]:
    """Recursively strip sensitive keys before persisting audit metadata."""
    if not data:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        lowered = str(key).lower()
        if any(fragment in lowered for fragment in REDACTED_KEY_FRAGMENTS):
            cleaned[key] = "[REDACTED]"
        elif isinstance(value, dict):
            cleaned[key] = sanitize_metadata(value)
        else:
            cleaned[key] = value
    return cleaned


def _get_client_ip(request) -> str | None:
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_event(
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor=None,
    actor_email: str = "",
    tenant=None,
    outcome: str = AuditOutcome.SUCCESS,
    metadata: dict[str, Any] | None = None,
    request=None,
) -> AuditLog:
    """Persist an immutable audit log record safely."""
    resolved_email = actor_email or (getattr(actor, "email", "") if actor else "")
    user_agent = ""
    if request is not None:
        user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:512]
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        actor_email=resolved_email,
        tenant=tenant,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        outcome=outcome,
        ip_address=_get_client_ip(request),
        user_agent=user_agent,
        metadata=sanitize_metadata(metadata),
    )
