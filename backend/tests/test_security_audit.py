"""Additional security audit tests covering auth edge cases, throttling, and tenant boundaries."""
import uuid
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone

import jwt
import pytest
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.authentication.models import ActionToken, ActionTokenPurpose, RefreshSession
from apps.authentication.services import issue_session_tokens
from apps.authentication.throttles import LoginRateThrottle
from apps.authentication.tokens import hash_token
from apps.tenants.models import TenantStatus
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
class TestSecurityAuditEdgeCases:
    def test_stale_corrupted_access_cookie_does_not_block_login(self, csrf_client, active_customer):
        csrf_client.cookies[settings.AUTH_COOKIE_ACCESS_NAME] = "corrupted.jwt.value"
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": active_customer.email, "password": STRONG_PASSWORD},
            format="json",
            **headers,
        )
        assert resp.status_code == 200
        assert settings.AUTH_COOKIE_ACCESS_NAME in resp.cookies
        assert resp.cookies[settings.AUTH_COOKIE_ACCESS_NAME].value != "corrupted.jwt.value"

    def test_logout_with_expired_access_cookie_revokes_without_rotating(
        self, csrf_client, active_customer
    ):
        _access, refresh, session = issue_session_tokens(active_customer)
        csrf_client.cookies[settings.AUTH_COOKIE_ACCESS_NAME] = _expired_access_token(
            active_customer
        )
        csrf_client.cookies[settings.AUTH_COOKIE_REFRESH_NAME] = refresh
        headers = get_csrf_header(csrf_client)

        resp = csrf_client.post("/api/v1/auth/logout/", format="json", **headers)
        assert resp.status_code == 200
        # Ensure cookies are cleared (empty value), never replaced with fresh JWTs
        assert resp.cookies[settings.AUTH_COOKIE_ACCESS_NAME].value == ""
        assert resp.cookies[settings.AUTH_COOKIE_REFRESH_NAME].value == ""
        assert RefreshSession.objects.filter(
            family_id=session.family_id, revoked_at__isnull=True
        ).count() == 0
        # No extra rotated session should have been created on logout
        assert RefreshSession.objects.filter(family_id=session.family_id).count() == 1

    def test_login_rate_limiting_returns_429(self, csrf_client, active_customer, monkeypatch):
        cache.clear()
        monkeypatch.setattr(LoginRateThrottle, "get_rate", lambda self: "2/minute")
        headers = get_csrf_header(csrf_client)
        payload = {"email": active_customer.email, "password": "WrongPassword999!"}

        assert csrf_client.post("/api/v1/auth/login/", payload, format="json", **headers).status_code == 401
        assert csrf_client.post("/api/v1/auth/login/", payload, format="json", **headers).status_code == 401
        throttled = csrf_client.post("/api/v1/auth/login/", payload, format="json", **headers)
        assert throttled.status_code == 429

    def test_platform_role_cannot_be_assigned_within_tenant_scope(
        self, platform_admin, active_customer, seeded_pbac, tenant_pair
    ):
        admin_client = auth_client_for_user(platform_admin)
        resp = admin_client.post(
            "/api/v1/permissions/assignments/roles/",
            {
                "user_id": str(tenant_pair["owner_a"].id),
                "role_id": str(seeded_pbac["platform-admin"].id),
                "tenant_id": str(tenant_pair["tenant_a"].id),
            },
            format="json",
        )
        assert resp.status_code == 403

    def test_spoofed_tenant_header_rejected_on_permissions_me(self, tenant_pair):
        client_a = auth_client_for_user(tenant_pair["owner_a"])
        resp = client_a.get(
            "/api/v1/permissions/me/",
            HTTP_X_TENANT_ID=str(tenant_pair["tenant_b"].id),
        )
        assert resp.status_code == 403

    def test_suspended_tenant_blocks_members_even_with_active_membership(self, tenant_pair):
        tenant_a = tenant_pair["tenant_a"]
        tenant_a.status = TenantStatus.SUSPENDED
        tenant_a.save(update_fields=["status"])

        client_a = auth_client_for_user(tenant_pair["owner_a"])
        assert client_a.get(f"/api/v1/tenants/{tenant_a.id}/").status_code == 403

    def test_password_change_revokes_other_sessions_only(self, active_customer):
        _a1, r1, s1 = issue_session_tokens(active_customer)
        _a2, r2, s2 = issue_session_tokens(active_customer)

        client = auth_client_for_user(active_customer)
        client.cookies[settings.AUTH_COOKIE_REFRESH_NAME] = r1
        resp = client.post(
            "/api/v1/auth/password/change/",
            {
                "current_password": STRONG_PASSWORD,
                "new_password": "BrandNewStrongPassword99!",
                "new_password_confirm": "BrandNewStrongPassword99!",
            },
            format="json",
        )
        assert resp.status_code == 200
        s1.refresh_from_db()
        s2.refresh_from_db()
        assert s1.revoked_at is None
        assert s2.revoked_at is not None

    def test_password_reset_confirm_updates_password_and_revokes_all_sessions(
        self, csrf_client, active_customer
    ):
        _a, _r, session = issue_session_tokens(active_customer)
        raw_reset = "reset-token-audit-123"
        ActionToken.objects.create(
            user=active_customer,
            purpose=ActionTokenPurpose.PASSWORD_RESET,
            token_hash=hash_token(raw_reset),
            expires_at=timezone.now() + timedelta(hours=1),
        )
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/password/reset/confirm/",
            {
                "token": raw_reset,
                "new_password": "ResetStrongPassword88!",
                "new_password_confirm": "ResetStrongPassword88!",
            },
            format="json",
            **headers,
        )
        assert resp.status_code == 200
        active_customer.refresh_from_db()
        assert active_customer.check_password("ResetStrongPassword88!")
        assert active_customer.password.startswith("argon2$")
        session.refresh_from_db()
        assert session.revoked_at is not None
