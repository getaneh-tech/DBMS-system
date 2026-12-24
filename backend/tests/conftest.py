"""Shared pytest fixtures for DBMS Phase 1 tests."""
import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.authentication.services import issue_session_tokens
from apps.permissions.models import Role, UserRoleAssignment
from apps.tenants.services import create_tenant_with_member

STRONG_PASSWORD = "StrongPassword123!"


@pytest.fixture(scope="function")
def seeded_pbac(db):
    call_command("seed_pbac")
    return {role.slug: role for role in Role.objects.all()}


@pytest.fixture
def csrf_client():
    """APIClient with CSRF checks enforced (matching real browser requests)."""
    return APIClient(enforce_csrf_checks=True)


def get_csrf_header(client: APIClient) -> dict[str, str]:
    resp = client.get("/api/v1/auth/csrf/")
    token = resp.cookies["csrftoken"].value
    return {"HTTP_X_CSRFTOKEN": token}


def auth_client_for_user(user, enforce_csrf: bool = False) -> APIClient:
    client = APIClient(enforce_csrf_checks=enforce_csrf)
    access, refresh, _ = issue_session_tokens(user)
    client.cookies["dbms_access"] = access
    client.cookies["dbms_refresh"] = refresh
    return client


@pytest.fixture
def active_customer(seeded_pbac):
    user = create_user_account(
        email="customer1@example.com",
        password=STRONG_PASSWORD,
        first_name="Selam",
        last_name="Tadesse",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(user=user, role=seeded_pbac["customer"], tenant=None)
    return user


@pytest.fixture
def other_customer(seeded_pbac):
    user = create_user_account(
        email="customer2@example.com",
        password=STRONG_PASSWORD,
        first_name="Dawit",
        last_name="Girma",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(user=user, role=seeded_pbac["customer"], tenant=None)
    return user


@pytest.fixture
def suspended_user(seeded_pbac):
    user = create_user_account(
        email="suspended@example.com",
        password=STRONG_PASSWORD,
        first_name="Suspended",
        last_name="User",
        is_email_verified=True,
        account_status=AccountStatus.SUSPENDED,
    )
    user.is_active = False
    user.save(update_fields=["is_active"])
    UserRoleAssignment.objects.create(user=user, role=seeded_pbac["customer"], tenant=None)
    return user


@pytest.fixture
def platform_admin(seeded_pbac):
    user = create_user_account(
        email="superadmin@example.com",
        password=STRONG_PASSWORD,
        first_name="Platform",
        last_name="Admin",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    UserRoleAssignment.objects.create(
        user=user,
        role=seeded_pbac["platform-super-admin"],
        tenant=None,
    )
    return user


@pytest.fixture
def tenant_pair(seeded_pbac):
    owner_a = create_user_account(
        email="owner.a@example.com",
        password=STRONG_PASSWORD,
        first_name="Owner",
        last_name="Alpha",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    owner_b = create_user_account(
        email="owner.b@example.com",
        password=STRONG_PASSWORD,
        first_name="Owner",
        last_name="Beta",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    tenant_a, _ = create_tenant_with_member(name="Addis Electronics", owner=owner_a)
    tenant_b, _ = create_tenant_with_member(name="Bole Fashion", owner=owner_b)

    UserRoleAssignment.objects.create(
        user=owner_a,
        role=seeded_pbac["business-owner"],
        tenant=tenant_a,
    )
    UserRoleAssignment.objects.create(
        user=owner_b,
        role=seeded_pbac["business-owner"],
        tenant=tenant_b,
    )
    return {
        "owner_a": owner_a,
        "owner_b": owner_b,
        "tenant_a": tenant_a,
        "tenant_b": tenant_b,
    }
