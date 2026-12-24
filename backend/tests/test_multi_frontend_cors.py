"""Tests verifying mandatory multi-frontend CORS, CSRF, and cookie settings."""
import pytest
from django.conf import settings

from tests.conftest import STRONG_PASSWORD


@pytest.mark.django_db
class TestMultiFrontendPortsAndCORS:
    @pytest.mark.parametrize(
        "origin",
        [
            "http://localhost:8080",
            "http://localhost:8070",
            "http://localhost:8060",
            "http://127.0.0.1:8080",
            "http://127.0.0.1:8070",
            "http://127.0.0.1:8060",
        ],
    )
    def test_cors_and_csrf_allow_all_three_mandatory_origins(self, client, origin):
        assert origin in settings.CORS_ALLOWED_ORIGINS
        assert origin in settings.CSRF_TRUSTED_ORIGINS
        resp = client.get("/api/v1/health/", HTTP_ORIGIN=origin)
        assert resp.status_code == 200
        assert resp.headers.get("Access-Control-Allow-Origin") == origin
        assert resp.headers.get("Access-Control-Allow-Credentials") == "true"

    @pytest.mark.parametrize(
        "origin",
        [
            "http://localhost:8080",
            "http://localhost:8070",
            "http://localhost:8060",
        ],
    )
    def test_cross_origin_csrf_and_login_flow_sets_httponly_cookies(
        self, csrf_client, active_customer, origin
    ):
        csrf_resp = csrf_client.get("/api/v1/auth/csrf/", HTTP_ORIGIN=origin)
        assert csrf_resp.status_code == 200
        csrf_token = csrf_resp.json()["data"]["csrf_token"]
        assert csrf_token

        login_resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": active_customer.email, "password": STRONG_PASSWORD},
            format="json",
            HTTP_ORIGIN=origin,
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        assert login_resp.status_code == 200
        assert login_resp.headers.get("Access-Control-Allow-Origin") == origin
        assert login_resp.headers.get("Access-Control-Allow-Credentials") == "true"
        assert login_resp.cookies[settings.AUTH_COOKIE_ACCESS_NAME]["httponly"] is True
        assert login_resp.cookies[settings.AUTH_COOKIE_REFRESH_NAME]["httponly"] is True
        assert "access_token" not in str(login_resp.json()).lower()

    def test_disallowed_origin_does_not_receive_cors_allow_header(self, client):
        resp = client.get("/api/v1/health/", HTTP_ORIGIN="https://evil.example.com")
        assert resp.status_code == 200
        assert "Access-Control-Allow-Origin" not in resp.headers
