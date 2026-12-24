"""User management service layer."""
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from apps.accounts.models import AccountStatus, User
from apps.audit.services import log_event


@transaction.atomic
def create_user_account(
    *,
    email: str,
    password: str | None = None,
    first_name: str = "",
    last_name: str = "",
    phone_number: str = "",
    is_email_verified: bool = False,
    account_status: str = AccountStatus.PENDING_VERIFICATION,
) -> User:
    """Create a user with normalized email, validated password, and initial status."""
    normalized_email = email.strip().lower()
    if password is not None:
        temp_user = User(
            email=normalized_email,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
        )
        validate_password(password, user=temp_user)

    user = User.objects.create_user(
        email=normalized_email,
        password=password,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        phone_number=phone_number.strip(),
        is_email_verified=is_email_verified,
        account_status=account_status,
        is_active=account_status != AccountStatus.DEACTIVATED,
    )
    return user


def update_user_profile(user: User, data: dict) -> User:
    """Update safe self-editable user profile fields."""
    allowed_fields = ("first_name", "last_name", "phone_number", "profile_image")
    updated_fields: list[str] = []
    for field in allowed_fields:
        if field in data:
            value = data[field]
            if isinstance(value, str):
                value = value.strip()
            setattr(user, field, value)
            updated_fields.append(field)

    if updated_fields:
        user.full_clean(exclude=["password"])
        updated_fields.append("updated_at")
        user.save(update_fields=updated_fields)
    return user


@transaction.atomic
def suspend_user(actor: User, target_user: User, reason: str = "", request=None) -> User:
    """Suspend a user account and revoke all active refresh sessions."""
    from apps.authentication.services import revoke_all_user_sessions

    target_user.account_status = AccountStatus.SUSPENDED
    target_user.is_active = False
    target_user.save(update_fields=["account_status", "is_active", "updated_at"])
    revoke_all_user_sessions(target_user, reason="account_suspended")
    log_event(
        action="user.suspended",
        resource_type="user",
        resource_id=str(target_user.id),
        actor=actor,
        outcome="success",
        metadata={"reason": reason},
        request=request,
    )
    return target_user


@transaction.atomic
def activate_user(actor: User, target_user: User, request=None) -> User:
    """Activate or reactivate a user account."""
    target_user.account_status = AccountStatus.ACTIVE
    target_user.is_active = True
    target_user.save(update_fields=["account_status", "is_active", "updated_at"])
    log_event(
        action="user.activated",
        resource_type="user",
        resource_id=str(target_user.id),
        actor=actor,
        outcome="success",
        request=request,
    )
    return target_user
