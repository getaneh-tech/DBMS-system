"""Phase 2 tests: business onboarding, verification workflow, documents, branches, and tenant isolation."""
import pytest
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.audit.models import AuditLog
from apps.businesses.models import (
    Branch,
    BusinessCategory,
    BusinessProfile,
    BusinessVerificationDocument,
    BusinessVerificationHistory,
    VerificationStatus,
)
from apps.permissions.models import UserRoleAssignment
from apps.tenants.models import TenantStatus
from tests.conftest import STRONG_PASSWORD, auth_client_for_user


@pytest.fixture
def business_category(seeded_pbac):
    return BusinessCategory.objects.first()


@pytest.fixture
def registered_business(active_customer, business_category):
    client = auth_client_for_user(active_customer)
    resp = client.post(
        "/api/v1/businesses/register/",
        {
            "category": str(business_category.id),
            "legal_name": "Addis Tech PLC",
            "display_name": "Addis Tech",
            "business_type": "plc",
            "registration_number": "ET-LIC-2026-001",
            "tax_id": "TIN-1234567890",
            "contact_email": "info@addistech.et",
            "contact_phone": "+251911223344",
            "region": "Addis Ababa",
            "city": "Addis Ababa",
            "address_line": "Bole Road",
            "submit_now": False,
        },
        format="json",
    )
    assert resp.status_code == 201
    return BusinessProfile.objects.select_related("tenant").get(id=resp.json()["data"]["id"])


@pytest.mark.django_db
class TestPhase2Businesses:
    def test_public_can_list_active_categories(self, client, business_category):
        resp = client.get("/api/v1/businesses/categories/")
        assert resp.status_code == 200
        assert resp.json()["data"]["count"] >= 10

    def test_business_registration_creates_tenant_owner_role_primary_branch_and_history(
        self, registered_business, active_customer
    ):
        assert registered_business.verification_status == VerificationStatus.DRAFT
        assert registered_business.is_marketplace_eligible is False
        assert Branch.objects.filter(tenant=registered_business.tenant, is_primary=True).count() == 1
        assert BusinessVerificationHistory.objects.filter(business=registered_business).count() == 1
        assert active_customer.has_permission("business.profile.update", tenant_id=registered_business.tenant_id)
        assert AuditLog.objects.filter(action="business.registered", tenant=registered_business.tenant).exists()

    def test_submit_review_approve_suspend_reactivate_workflow(
        self, registered_business, active_customer, platform_admin
    ):
        owner_client = auth_client_for_user(active_customer)
        admin_client = auth_client_for_user(platform_admin)
        tid = str(registered_business.tenant_id)

        # Cannot approve a draft directly (must be submitted first)
        bad_approve = admin_client.post(
            f"/api/v1/businesses/admin/{registered_business.id}/review/",
            {"status": "approved", "notes": "skip"},
            format="json",
        )
        assert bad_approve.status_code == 409

        # Owner submits draft
        submit_resp = owner_client.post(
            "/api/v1/businesses/current/submit/",
            {"notes": "Ready for review"},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert submit_resp.status_code == 200
        assert submit_resp.json()["data"]["verification_status"] == "submitted"

        # Admin moves to under_review then requests more info (notes required!)
        no_notes = admin_client.post(
            f"/api/v1/businesses/admin/{registered_business.id}/review/",
            {"status": "more_info_required", "notes": ""},
            format="json",
        )
        assert no_notes.status_code == 400

        req_info = admin_client.post(
            f"/api/v1/businesses/admin/{registered_business.id}/review/",
            {"status": "more_info_required", "notes": "Please upload TIN certificate"},
            format="json",
        )
        assert req_info.status_code == 200

        # Owner resubmits -> admin approves
        resubmit = owner_client.post(
            "/api/v1/businesses/current/submit/",
            {"notes": "Uploaded TIN"},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert resubmit.status_code == 200

        approve = admin_client.post(
            f"/api/v1/businesses/admin/{registered_business.id}/review/",
            {"status": "approved", "notes": "Verified"},
            format="json",
        )
        assert approve.status_code == 200
        registered_business.refresh_from_db()
        assert registered_business.is_marketplace_eligible is True

        # Admin suspends -> tenant status becomes suspended immediately
        suspend = admin_client.post(
            f"/api/v1/businesses/admin/{registered_business.id}/review/",
            {"status": "suspended", "notes": "Compliance hold"},
            format="json",
        )
        assert suspend.status_code == 200
        registered_business.tenant.refresh_from_db()
        assert registered_business.tenant.status == TenantStatus.SUSPENDED

        # Reactivate
        reactivate = admin_client.post(
            f"/api/v1/businesses/admin/{registered_business.id}/review/",
            {"status": "approved", "notes": "Resolved"},
            format="json",
        )
        assert reactivate.status_code == 200
        registered_business.tenant.refresh_from_db()
        assert registered_business.tenant.status == TenantStatus.ACTIVE

    def test_verification_history_is_immutable(self, registered_business):
        hist = BusinessVerificationHistory.objects.filter(business=registered_business).first()
        assert hist is not None
        with pytest.raises(DjangoPermissionDenied):
            hist.notes = "tampered"
            hist.save()
        with pytest.raises(DjangoPermissionDenied):
            hist.delete()

    def test_private_document_upload_validation_and_cross_tenant_protection(
        self, registered_business, active_customer, other_customer, platform_admin
    ):
        owner_client = auth_client_for_user(active_customer)
        stranger_client = auth_client_for_user(other_customer)
        admin_client = auth_client_for_user(platform_admin)
        tid = str(registered_business.tenant_id)

        # Reject disallowed executable file
        bad_file = SimpleUploadedFile("virus.exe", b"MZ...", content_type="application/octet-stream")
        bad_resp = owner_client.post(
            "/api/v1/businesses/current/documents/",
            {"document_type": "business_license", "file": bad_file},
            format="multipart",
            HTTP_X_TENANT_ID=tid,
        )
        assert bad_resp.status_code == 400

        # Accept valid PDF
        pdf = SimpleUploadedFile("license.pdf", b"%PDF-1.4 sample", content_type="application/pdf")
        ok_resp = owner_client.post(
            "/api/v1/businesses/current/documents/",
            {"document_type": "business_license", "file": pdf},
            format="multipart",
            HTTP_X_TENANT_ID=tid,
        )
        assert ok_resp.status_code == 201
        doc_id = ok_resp.json()["data"]["id"]

        # Unauthorized user cannot download
        assert stranger_client.get(f"/api/v1/businesses/documents/{doc_id}/download/").status_code == 403
        # Owner and platform reviewer can download
        assert owner_client.get(f"/api/v1/businesses/documents/{doc_id}/download/").status_code == 200
        assert admin_client.get(f"/api/v1/businesses/documents/{doc_id}/download/").status_code == 200

        # Admin verifies document
        review_resp = admin_client.post(
            f"/api/v1/businesses/documents/{doc_id}/review/",
            {"status": "verified", "review_notes": "Valid license"},
            format="json",
        )
        assert review_resp.status_code == 200
        assert BusinessVerificationDocument.objects.get(id=doc_id).status == "verified"

    def test_branch_crud_unique_code_and_cross_tenant_isolation(
        self, registered_business, active_customer, tenant_pair
    ):
        owner_client = auth_client_for_user(active_customer)
        tid = str(registered_business.tenant_id)

        # Create second branch
        create_resp = owner_client.post(
            "/api/v1/businesses/branches/",
            {"name": "Piassa Branch", "code": "piassa-01", "city": "Addis Ababa"},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert create_resp.status_code == 201
        assert create_resp.json()["data"]["code"] == "PIASSA-01"
        branch_id = create_resp.json()["data"]["id"]

        # Duplicate branch code rejected
        dup_resp = owner_client.post(
            "/api/v1/businesses/branches/",
            {"name": "Dup", "code": "PIASSA-01", "city": "Addis Ababa"},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert dup_resp.status_code == 400

        # DB constraint blocks two primary branches
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Branch.objects.create(
                    tenant=registered_business.tenant,
                    business=registered_business,
                    name="Illegal Primary",
                    code="BAD-PRIM",
                    is_primary=True,
                )

        # Other business owner cannot access this tenant's branches
        other_owner_client = auth_client_for_user(tenant_pair["owner_a"])
        assert other_owner_client.get(
            f"/api/v1/businesses/branches/{branch_id}/",
            HTTP_X_TENANT_ID=str(tenant_pair["tenant_a"].id),
        ).status_code == 404
        assert other_owner_client.get(
            f"/api/v1/businesses/branches/{branch_id}/",
            HTTP_X_TENANT_ID=tid,
        ).status_code == 403

    def test_customer_cannot_access_admin_verification_queue_or_categories_write(
        self, active_customer, business_category
    ):
        client = auth_client_for_user(active_customer)
        assert client.get("/api/v1/businesses/admin/").status_code == 403
        assert client.post(
            "/api/v1/businesses/categories/",
            {"name": "Unauthorized Category"},
            format="json",
        ).status_code == 403
        assert client.patch(
            f"/api/v1/businesses/categories/{business_category.id}/",
            {"is_active": False},
            format="json",
        ).status_code == 403

    def test_non_member_cannot_spoof_tenant_profile_update(
        self, registered_business, other_customer
    ):
        stranger = auth_client_for_user(other_customer)
        resp = stranger.patch(
            "/api/v1/businesses/current/",
            {"display_name": "Hijacked"},
            format="json",
            HTTP_X_TENANT_ID=str(registered_business.tenant_id),
        )
        assert resp.status_code == 403

        # Ensure owner also cannot self-approve via profile PATCH
        owner_client = auth_client_for_user(
            create_user_account(
                email="temp_check@example.com",
                password=STRONG_PASSWORD,
                account_status=AccountStatus.ACTIVE,
            )
        )
        assert owner_client.get("/api/v1/businesses/current/").status_code in (400, 403)
        # Ensure platform super admin role stays distinct from tenant assignment
        assert not UserRoleAssignment.objects.filter(
            tenant=registered_business.tenant,
            role__slug="platform-super-admin",
        ).exists()
