"""Centralized authentication and refresh-session management services."""
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, ValidationError

from apps.accounts.models import AccountStatus, User
from apps.accounts.services import create_user_account
from apps.audit.models import AuditOutcome
from apps.audit.services import log_event
from apps.authentication.google import GoogleAuthError, verify_google_identity_token
from apps.authentication.models import (
    ActionToken,
    ActionTokenPurpose,
    ExternalIdentity,
    ExternalProvider,
    RefreshSession,
)
from apps.authentication.tokens import (
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_jwt,
    hash_token,
)
from apps.permissions.models import Role, UserRoleAssignment


def _client_meta(request) -> tuple[str | None, str]:
    if request is None:
        return None, ""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    ua = (request.META.get("HTTP_USER_AGENT") or "")[:512]
    return ip, ua


def _assign_default_customer_role(user: User) -> None:
    """Attach the baseline customer role if seeded (never hardcoded into access checks)."""
    role = Role.objects.filter(slug="customer").first()
    if role is not None:
        UserRoleAssignment.objects.get_or_create(
            user=user,
            role=role,
            tenant=None,
            defaults={"is_active": True},
        )


def _create_action_token(user: User, purpose: str, ttl_hours: int) -> str:
    raw = secrets.token_urlsafe(32)
    ActionToken.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(
        used_at=timezone.now()
    )
    ActionToken.objects.create(
        user=user,
        purpose=purpose,
        token_hash=hash_token(raw),
        expires_at=timezone.now() + timedelta(hours=ttl_hours),
    )
    return raw


@transaction.atomic
def issue_session_tokens(user: User, request=None, family_id: uuid.UUID | None = None) -> tuple[str, str, RefreshSession]:
    """Create a new refresh session row and return signed (access_jwt, refresh_jwt, session)."""
    fid = family_id or uuid.uuid4()
    jti = uuid.uuid4()
    refresh_jwt, expires_at = create_refresh_token(user, family_id=fid, jti=jti)
    access_jwt = create_access_token(user)
    ip, ua = _client_meta(request)

    session = RefreshSession.objects.create(
        user=user,
        family_id=fid,
        jti=jti,
        token_hash=hash_token(refresh_jwt),
        expires_at=expires_at,
        ip_address=ip,
        user_agent=ua,
    )
    return access_jwt, refresh_jwt, session


@transaction.atomic
def revoke_family(family_id: uuid.UUID, reason: str = "family_revoked") -> int:
    return RefreshSession.objects.filter(
        family_id=family_id,
        revoked_at__isnull=True,
    ).update(revoked_at=timezone.now(), revocation_reason=reason)


@transaction.atomic
def revoke_all_user_sessions(user: User, reason: str = "logout_all", exclude_family_id=None) -> int:
    qs = RefreshSession.objects.filter(user=user, revoked_at__isnull=True)
    if exclude_family_id is not None:
        qs = qs.exclude(family_id=exclude_family_id)
    return qs.update(revoked_at=timezone.now(), revocation_reason=reason)


@transaction.atomic
def revoke_session_by_token(raw_refresh_token: str | None, reason: str = "logout") -> None:
    if not raw_refresh_token:
        return
    token_hash = hash_token(raw_refresh_token)
    session = RefreshSession.objects.select_for_update().filter(token_hash=token_hash).first()
    if session is not None:
        revoke_family(session.family_id, reason=reason)


def rotate_refresh_token(raw_refresh_token: str, request=None) -> tuple[str, str | None, User]:
    """
    Validate and rotate a refresh token atomically with concurrency grace window.

    - Valid unrotated token: mints a new RefreshSession in the same family and marks old rotated.
    - Already rotated within grace window: issues only a new access token so parallel
      requests do not falsely invalidate the user's session.
    - Reused outside grace window: revokes the entire token family, commits the revocation
      and security audit log, and raises AuthenticationFailed.
    """
    try:
        decode_jwt(raw_refresh_token, expected_type="refresh")
    except TokenValidationError as exc:
        raise AuthenticationFailed("Invalid or expired refresh token.") from exc

    token_hash = hash_token(raw_refresh_token)
    error_message: str | None = None
    result: tuple[str, str | None, User] | None = None

    with transaction.atomic():
        session = (
            RefreshSession.objects.select_for_update()
            .select_related("user")
            .filter(token_hash=token_hash)
            .first()
        )
        if session is None:
            raise AuthenticationFailed("Session not found or expired.")

        now = timezone.now()
        user = session.user

        if not user.can_authenticate():
            revoke_family(session.family_id, reason="account_inactive_or_suspended")
            error_message = "Account is inactive or suspended."
        elif session.is_revoked:
            revoke_family(session.family_id, reason="revoked_token_reuse")
            log_event(
                action="auth.refresh_reuse_detected",
                resource_type="refresh_session",
                resource_id=str(session.id),
                actor=user,
                outcome=AuditOutcome.DENIED,
                metadata={"family_id": str(session.family_id), "reason": "revoked_token"},
                request=request,
            )
            error_message = "Session has been revoked. Please sign in again."
        elif now >= session.expires_at:
            session.revoked_at = now
            session.revocation_reason = "expired"
            session.save(update_fields=["revoked_at", "revocation_reason"])
            error_message = "Session has expired. Please sign in again."
        elif session.rotated_at is not None:
            elapsed = (now - session.rotated_at).total_seconds()
            replacement = session.replaced_by
            if (
                elapsed <= settings.JWT_REFRESH_GRACE_SECONDS
                and replacement is not None
                and not replacement.is_revoked
                and now < replacement.expires_at
            ):
                result = (create_access_token(user), None, user)
            else:
                revoke_family(session.family_id, reason="reuse_detected")
                log_event(
                    action="auth.refresh_reuse_detected",
                    resource_type="refresh_session",
                    resource_id=str(session.id),
                    actor=user,
                    outcome=AuditOutcome.DENIED,
                    metadata={
                        "family_id": str(session.family_id),
                        "elapsed_seconds": round(elapsed, 2),
                    },
                    request=request,
                )
                error_message = "Session compromised or expired. Please sign in again."
        else:
            new_access, new_refresh, new_session = issue_session_tokens(
                user,
                request=request,
                family_id=session.family_id,
            )
            session.rotated_at = now
            session.replaced_by = new_session
            session.save(update_fields=["rotated_at", "replaced_by"])
            result = (new_access, new_refresh, user)

    if error_message is not None:
        raise AuthenticationFailed(error_message)
    assert result is not None
    return result


def register_user(
    *,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    phone_number: str = "",
    request=None,
) -> tuple[User, str]:
    """Register a new user account and generate an email verification token."""
    normalized_email = email.strip().lower()
    if User.objects.filter(email__iexact=normalized_email).exists():
        raise ValidationError({"email": ["An account with this email already exists."]})

    with transaction.atomic():
        user = create_user_account(
            email=normalized_email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            is_email_verified=False,
            account_status=AccountStatus.PENDING_VERIFICATION,
        )
        _assign_default_customer_role(user)
        raw_token = _create_action_token(
            user,
            ActionTokenPurpose.EMAIL_VERIFICATION,
            settings.EMAIL_VERIFICATION_TOKEN_TTL_HOURS,
        )

    verify_url = f"{settings.FRONTEND_BASE_URL}/verify-email?token={raw_token}"
    send_mail(
        subject="Verify your DBMS email address",
        message=f"Welcome to DBMS. Verify your email using this link: {verify_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    log_event(
        action="auth.registered",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        outcome=AuditOutcome.SUCCESS,
        request=request,
    )
    return user, raw_token


def authenticate_with_email(*, email: str, password: str, request=None) -> User:
    """Authenticate a user with email/password, checking account status."""
    normalized_email = email.strip().lower()
    existing_user = User.objects.filter(email__iexact=normalized_email).first()

    if existing_user is not None and not existing_user.can_authenticate():
        log_event(
            action="auth.login_blocked",
            resource_type="user",
            resource_id=str(existing_user.id),
            actor_email=normalized_email,
            outcome=AuditOutcome.DENIED,
            metadata={"account_status": existing_user.account_status},
            request=request,
        )
        raise AuthenticationFailed("This account is suspended or deactivated.")

    user = authenticate(request=request, username=normalized_email, password=password)
    if user is None:
        log_event(
            action="auth.login_failed",
            resource_type="user",
            resource_id=str(existing_user.id) if existing_user else "",
            actor_email=normalized_email,
            outcome=AuditOutcome.FAILURE,
            request=request,
        )
        raise AuthenticationFailed("Invalid email or password.")

    if not user.can_authenticate():
        raise AuthenticationFailed("This account is suspended or deactivated.")

    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])
    log_event(
        action="auth.login_succeeded",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        outcome=AuditOutcome.SUCCESS,
        request=request,
    )
    return user


def change_password(
    *,
    user: User,
    current_password: str,
    new_password: str,
    current_refresh_token: str | None = None,
    request=None,
) -> None:
    if not user.check_password(current_password):
        raise ValidationError({"current_password": ["Current password is incorrect."]})
    validate_password(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])

    keep_family = None
    if current_refresh_token:
        current = RefreshSession.objects.filter(token_hash=hash_token(current_refresh_token)).first()
        keep_family = current.family_id if current else None

    revoke_all_user_sessions(user, reason="password_changed", exclude_family_id=keep_family)
    log_event(
        action="auth.password_changed",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        outcome=AuditOutcome.SUCCESS,
        request=request,
    )


def request_password_reset(*, email: str, request=None) -> None:
    """Create a password reset token silently (never leaks whether an email exists)."""
    normalized_email = email.strip().lower()
    user = User.objects.filter(email__iexact=normalized_email).first()
    if user is None or not user.can_authenticate():
        return

    raw_token = _create_action_token(
        user,
        ActionTokenPurpose.PASSWORD_RESET,
        settings.PASSWORD_RESET_TOKEN_TTL_HOURS,
    )
    reset_url = f"{settings.FRONTEND_BASE_URL}/reset-password?token={raw_token}"
    send_mail(
        subject="Reset your DBMS password",
        message=f"Reset your password using this link: {reset_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    log_event(
        action="auth.password_reset_requested",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        outcome=AuditOutcome.SUCCESS,
        request=request,
    )


@transaction.atomic
def confirm_password_reset(*, raw_token: str, new_password: str, request=None) -> None:
    token_obj = (
        ActionToken.objects.select_for_update()
        .select_related("user")
        .filter(
            token_hash=hash_token(raw_token),
            purpose=ActionTokenPurpose.PASSWORD_RESET,
        )
        .first()
    )
    if token_obj is None or not token_obj.is_valid:
        raise ValidationError({"token": ["Password reset link is invalid or has expired."]})

    user = token_obj.user
    if not user.can_authenticate():
        raise AuthenticationFailed("This account is suspended or deactivated.")

    validate_password(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    token_obj.used_at = timezone.now()
    token_obj.save(update_fields=["used_at"])
    revoke_all_user_sessions(user, reason="password_reset")
    log_event(
        action="auth.password_reset_completed",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        outcome=AuditOutcome.SUCCESS,
        request=request,
    )


@transaction.atomic
def verify_email_token(*, raw_token: str, request=None) -> User:
    token_obj = (
        ActionToken.objects.select_for_update()
        .select_related("user")
        .filter(
            token_hash=hash_token(raw_token),
            purpose=ActionTokenPurpose.EMAIL_VERIFICATION,
        )
        .first()
    )
    if token_obj is None or not token_obj.is_valid:
        raise ValidationError({"token": ["Email verification link is invalid or has expired."]})

    user = token_obj.user
    user.is_email_verified = True
    if user.account_status == AccountStatus.PENDING_VERIFICATION:
        user.account_status = AccountStatus.ACTIVE
    user.save(update_fields=["is_email_verified", "account_status", "updated_at"])
    token_obj.used_at = timezone.now()
    token_obj.save(update_fields=["used_at"])
    log_event(
        action="auth.email_verified",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        outcome=AuditOutcome.SUCCESS,
        request=request,
    )
    return user


def authenticate_with_google(*, raw_id_token: str, request=None) -> User:
    """Validate Google ID token, securely link or create user, and enforce account status."""
    try:
        identity = verify_google_identity_token(raw_id_token)
    except GoogleAuthError as exc:
        log_event(
            action="auth.google_failed",
            resource_type="external_identity",
            outcome=AuditOutcome.FAILURE,
            metadata={"reason": str(exc)},
            request=request,
        )
        raise AuthenticationFailed(str(exc)) from exc

    with transaction.atomic():
        external = (
            ExternalIdentity.objects.select_related("user")
            .filter(provider=ExternalProvider.GOOGLE, provider_subject=identity.subject)
            .first()
        )

        if external is not None:
            user = external.user
            if not user.can_authenticate():
                raise AuthenticationFailed("This account is suspended or deactivated.")
        else:
            existing_user = User.objects.filter(email__iexact=identity.email).first()
            if existing_user is not None:
                if not existing_user.can_authenticate():
                    raise AuthenticationFailed("This account is suspended or deactivated.")
                user = existing_user
                if not user.is_email_verified:
                    user.is_email_verified = True
                    if user.account_status == AccountStatus.PENDING_VERIFICATION:
                        user.account_status = AccountStatus.ACTIVE
                    user.save(update_fields=["is_email_verified", "account_status", "updated_at"])
            else:
                user = create_user_account(
                    email=identity.email,
                    password=None,
                    first_name=identity.first_name,
                    last_name=identity.last_name,
                    is_email_verified=True,
                    account_status=AccountStatus.ACTIVE,
                )
                _assign_default_customer_role(user)

            ExternalIdentity.objects.create(
                user=user,
                provider=ExternalProvider.GOOGLE,
                provider_subject=identity.subject,
                email=identity.email,
                is_verified=True,
            )

        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        log_event(
            action="auth.google_succeeded",
            resource_type="user",
            resource_id=str(user.id),
            actor=user,
            outcome=AuditOutcome.SUCCESS,
            request=request,
        )
        return user
