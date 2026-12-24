"""Tests for custom User model and user management endpoints."""
import pytest
from django.db import IntegrityError

from apps.accounts.models import AccountStatus, User
from apps.accounts.services import create_user_account
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.mark.django_db
class TestUserModelAndManagement:
    def test_create_user_hashes_password_with_argon2(self):
        user = create_user_account(
            email="Abebe@Example.com",
            password=STRONG_PASSWORD,
            first_name="Abebe",
            last_name="Kebede",
            phone_number="+251911223344",
        )
        assert user.email == "abebe@example.com"
        assert user.password.startswith("argon2$")
        assert user.check_password(STRONG_PASSWORD)
        assert user.account_status == AccountStatus.PENDING_VERIFICATION

    def test_email_uniqueness_is_enforced_case_insensitively(self):
        create_user_account(email="unique@example.com", password=STRONG_PASSWORD)
        with pytest.raises(IntegrityError):
            User.objects.create(email="UNIQUE@example.com", password="x")

    def test_customer_cannot_access_another_customers_profile(self, active_customer, other_customer):
        client = auth_client_for_user(active_customer)
        resp = client.get(f"/api/v1/users/{other_customer.id}/")
        assert resp.status_code == 403

        own_resp = client.get(f"/api/v1/users/{active_customer.id}/")
        assert own_resp.status_code == 200
        assert "password" not in own_resp.json()["data"]

    def test_platform_admin_can_list_and_suspend_user(self, platform_admin, active_customer):
        client = auth_client_for_user(platform_admin)
        list_resp = client.get("/api/v1/users/")
        assert list_resp.status_code == 200
        assert list_resp.json()["data"]["count"] >= 2

        suspend_resp = client.post(
            f"/api/v1/users/{active_customer.id}/suspend/",
            {"reason": "Policy violation"},
            format="json",
        )
        assert suspend_resp.status_code == 200
        active_customer.refresh_from_db()
        assert active_customer.account_status == AccountStatus.SUSPENDED
        assert active_customer.is_active is False

    def test_unauthenticated_user_cannot_access_protected_endpoints(self, csrf_client):
        assert csrf_client.get("/api/v1/auth/me/").status_code == 401
        assert csrf_client.get("/api/v1/users/").status_code == 401
        assert csrf_client.get("/api/v1/tenants/memberships/").status_code == 401
        assert csrf_client.get("/api/v1/permissions/me/").status_code == 401
