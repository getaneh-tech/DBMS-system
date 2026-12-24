"""Tests for Google OAuth 2.0 / OIDC identity token verification."""
from unittest.mock import patch

import pytest
from django.conf import settings

from apps.accounts.models import User
from apps.authentication.models import ExternalIdentity
from tests.conftest import get_csrf_header


@pytest.mark.django_db
class TestGoogleAuthentication:
    @pytest.fixture(autouse=True)
    def configure_google_client_id(self, settings):
        settings.GOOGLE_OAUTH_CLIENT_ID = "test-client-id.apps.googleusercontent.com"

    @patch("apps.authentication.google.google_id_token.verify_oauth2_token")
    def test_google_signin_creates_verified_user_and_sets_cookies(
        self, mock_verify, csrf_client, seeded_pbac
    ):
        mock_verify.return_value = {
            "iss": "https://accounts.google.com",
            "sub": "google-sub-001",
            "email": "google.user@example.com",
            "email_verified": True,
            "given_name": "Hana",
            "family_name": "Bekele",
        }
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/google/",
            {"id_token": "mocked-valid-google-token"},
            format="json",
            **headers,
        )
        assert resp.status_code == 200
        assert settings.AUTH_COOKIE_ACCESS_NAME in resp.cookies
        assert settings.AUTH_COOKIE_REFRESH_NAME in resp.cookies
        assert "access_token" not in str(resp.json()).lower()
        assert User.objects.filter(email="google.user@example.com", is_email_verified=True).exists()
        assert ExternalIdentity.objects.filter(provider_subject="google-sub-001").exists()

    @patch("apps.authentication.google.google_id_token.verify_oauth2_token")
    def test_google_signin_links_existing_account_without_duplicates(
        self, mock_verify, csrf_client, active_customer
    ):
        mock_verify.return_value = {
            "iss": "https://accounts.google.com",
            "sub": "google-sub-linked",
            "email": active_customer.email,
            "email_verified": True,
            "given_name": "Selam",
            "family_name": "Tadesse",
        }
        initial_count = User.objects.count()
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/google/",
            {"id_token": "mocked-valid-google-token"},
            format="json",
            **headers,
        )
        assert resp.status_code == 200
        assert User.objects.count() == initial_count
        assert ExternalIdentity.objects.filter(user=active_customer).count() == 1

    @patch("apps.authentication.google.google_id_token.verify_oauth2_token")
    def test_google_signin_rejects_unverified_email(self, mock_verify, csrf_client):
        mock_verify.return_value = {
            "iss": "https://accounts.google.com",
            "sub": "google-sub-unverified",
            "email": "unverified@example.com",
            "email_verified": False,
        }
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/google/",
            {"id_token": "mocked-unverified"},
            format="json",
            **headers,
        )
        assert resp.status_code == 401
        assert not User.objects.filter(email="unverified@example.com").exists()

    @patch("apps.authentication.google.google_id_token.verify_oauth2_token")
    def test_google_signin_rejects_untrusted_issuer(self, mock_verify, csrf_client):
        mock_verify.return_value = {
            "iss": "https://evil.example.com",
            "sub": "google-sub-bad-iss",
            "email": "bad@example.com",
            "email_verified": True,
        }
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/google/",
            {"id_token": "mocked-bad-iss"},
            format="json",
            **headers,
        )
        assert resp.status_code == 401

    @patch("apps.authentication.google.google_id_token.verify_oauth2_token")
    def test_google_signin_rejects_invalid_signature(self, mock_verify, csrf_client):
        mock_verify.side_effect = ValueError("Token signature invalid")
        headers = get_csrf_header(csrf_client)
        resp = csrf_client.post(
            "/api/v1/auth/google/",
            {"id_token": "bad-token"},
            format="json",
            **headers,
        )
        assert resp.status_code == 401
