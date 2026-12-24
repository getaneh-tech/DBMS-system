"""Authentication, HttpOnly JWT cookie, refresh rotation, reuse detection, and CSRF tests."""
import uuid
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone

import jwt
import pytest
from django.conf import settings
from django.core import mail
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from apps.accounts.models import AccountStatus
from apps.audit.models import AuditLog
from apps.authentication.models import ActionToken, ActionTokenPurpose, RefreshSession
from apps.authentication.services import (
    issue_session_tokens,
    request_password_reset,
    rotate_refresh_token,
)
from apps.authentication.tokens import hash_token
from tests.conftest import STRONG_PASSWORD, auth_client_for_user, get_csrf_header


def _expired_access_token(user) -> str:
    now = datetime.now(dt_timezone.utc) - timedelta(hours=1)
    return jwt.encode(
        {
            "sub": str(user.id),
            "jti": str(uuid.uuid4()),
            "typ": "access",
            "iss": settings.JWT_ISSUER,
            "aud": settings.JWT_AUDIENCE,
            "iat": int((now - timedelta(minutes=15)).timestamp()),
            "exp": int(now.timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


@pytest.mark.django_db
class TestCookieAuthentication:
    def test_register_sets_httponly_cookies_and_hides_tokens_from_json(self, csrf_client, seeded_pbac):
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/register/",
            {
                "first_name": "Meron",
                "last_name": "Alemu",
                "email": "meron@example.com",
                "phone_number": "+251911001122",
                "password": STRONG_PASSWORD,
                "password_confirm": STRONG_PASSWORD,
            },
            format="json",
            **headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["success"] is True
        body_text = str(body).lower()
        assert "access_token" not in body_text
        assert "refresh_token" not in body_text
        assert settings.AUTH_COOKIE_ACCESS_NAME in resp.cookies
        assert settings.AUTH_COOKIE_REFRESH_NAME in resp.cookies
        assert resp.cookies[settings.AUTH_COOKIE_ACCESS_NAME]["httponly"] is True
        assert resp.cookies[settings.AUTH_COOKIE_REFRESH_NAME]["httponly"] is True
        assert len(mail.outbox) == 1

    def test_login_and_logout_flow(self, csrf_client, active_customer):
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": active_customer.email, "password": STRONG_PASSWORD},
            format="json",
            **headers,
        )
        assert resp.status_code == 200
        assert "password" not in str(resp.json()).lower()
        assert RefreshSession.objects.filter(user=active_customer, revoked_at__isnull=True).count() == 1

        # Current user endpoint works using cookies
        me_resp = csrf_client.get("/api/v1/auth/me/")
        assert me_resp.status_code == 200
        assert me_resp.json()["data"]["user"]["email"] == active_customer.email

        # Logout revokes session and clears cookies
        logout_resp = csrf_client.post("/api/v1/auth/logout/", format="json", **headers)
        assert logout_resp.status_code == 200
        assert RefreshSession.objects.filter(user=active_customer, revoked_at__isnull=True).count() == 0

    def test_invalid_credentials_rejected(self, csrf_client, active_customer):
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": active_customer.email, "password": "WrongPassword999!"},
            format="json",
            **headers,
        )
        assert resp.status_code == 401
        assert resp.json()["success"] is False

    def test_suspended_account_cannot_login_or_use_protected_endpoints(self, csrf_client, suspended_user):
        headers = get_csrf_header(csrf_client)
        login_resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": suspended_user.email, "password": STRONG_PASSWORD},
            format="json",
            **headers,
        )
        assert login_resp.status_code == 401

        client = auth_client_for_user(suspended_user)
        assert client.get("/api/v1/auth/me/").status_code == 401

    def test_csrf_protection_blocks_unsafe_requests_without_token(self, csrf_client, active_customer):
        # Login without CSRF header fails with 403
        login_resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": active_customer.email, "password": STRONG_PASSWORD},
            format="json",
        )
        assert login_resp.status_code == 403

        # Authenticated unsafe request without CSRF header fails with 403
        auth_client = auth_client_for_user(active_customer, enforce_csrf=True)
        resp = auth_client.patch(
            "/api/v1/users/me/profile/",
            {"first_name": "Changed"},
            format="json",
        )
        assert resp.status_code == 403

    def test_expired_access_token_automatically_rotates_via_refresh_cookie(self, active_customer):
        access, refresh, old_session = issue_session_tokens(active_customer)
        client = auth_client_for_user(active_customer)
        client.cookies[settings.AUTH_COOKIE_ACCESS_NAME] = _expired_access_token(active_customer)
        client.cookies[settings.AUTH_COOKIE_REFRESH_NAME] = refresh

        resp = client.get("/api/v1/auth/me/")
        assert resp.status_code == 200
        assert settings.AUTH_COOKIE_ACCESS_NAME in resp.cookies
        assert settings.AUTH_COOKIE_REFRESH_NAME in resp.cookies
        assert resp.cookies[settings.AUTH_COOKIE_REFRESH_NAME].value != refresh

        old_session.refresh_from_db()
        assert old_session.rotated_at is not None
        assert old_session.replaced_by_id is not None

    def test_concurrent_requests_within_grace_window_do_not_revoke_family(self, active_customer):
        _access, old_refresh, old_session = issue_session_tokens(active_customer)
        new_access_1, new_refresh_1, _ = rotate_refresh_token(old_refresh)
        assert new_access_1 and new_refresh_1

        # Second concurrent request using old_refresh immediately after rotation
        new_access_2, new_refresh_2, _ = rotate_refresh_token(old_refresh)
        assert new_access_2
        assert new_refresh_2 is None  # Does not re-rotate during grace window

        assert RefreshSession.objects.filter(
            family_id=old_session.family_id, revoked_at__isnull=True
        ).count() == 2

    def test_refresh_token_reuse_outside_grace_window_revokes_entire_family(self, active_customer):
        _access, old_refresh, old_session = issue_session_tokens(active_customer)
        rotate_refresh_token(old_refresh)

        # Simulate reuse well past the grace window
        old_session.refresh_from_db()
        old_session.rotated_at = timezone.now() - timedelta(seconds=settings.JWT_REFRESH_GRACE_SECONDS + 30)
        old_session.save(update_fields=["rotated_at"])

        with pytest.raises(AuthenticationFailed):
            rotate_refresh_token(old_refresh)

        assert RefreshSession.objects.filter(
            family_id=old_session.family_id, revoked_at__isnull=True
        ).count() == 0
        assert AuditLog.objects.filter(action="auth.refresh_reuse_detected", actor=active_customer).exists()

    def test_password_reset_and_email_verification_flow(self, csrf_client, active_customer):
        active_customer.account_status = AccountStatus.PENDING_VERIFICATION
        active_customer.is_email_verified = False
        active_customer.save(update_fields=["account_status", "is_email_verified"])

        # Seed verification token directly
        verify_raw = "verify-test-token-123"
        ActionToken.objects.create(
            user=active_customer,
            purpose=ActionTokenPurpose.EMAIL_VERIFICATION,
            token_hash=hash_token(verify_raw),
            expires_at=timezone.now() + timedelta(hours=1),
        )
        headers = get_csrf_header(csrf_client)
        verify_resp = csrf_client.post(
            "/api/v1/auth/email/verify/",
            {"token": verify_raw},
            format="json",
            **headers,
        )
        assert verify_resp.status_code == 200
        active_customer.refresh_from_db()
        assert active_customer.is_email_verified is True
        assert active_customer.account_status == AccountStatus.ACTIVE

        # Password reset request always succeeds silently
        reset_req_resp = csrf_client.post(
            "/api/v1/auth/password/reset/",
            {"email": "nonexistent@example.com"},
            format="json",
            **headers,
        )
        assert reset_req_resp.status_code == 200

        request_password_reset(email=active_customer.email)
        assert len(mail.outbox) >= 1
