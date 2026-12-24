"""Business onboarding, verification workflow, document, and branch services."""
import os

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.businesses.models import (
    Branch,
    BusinessCategory,
    BusinessProfile,
    BusinessVerificationDocument,
    BusinessVerificationHistory,
    DocumentStatus,
    VerificationStatus,
)
from apps.permissions.models import Role, UserRoleAssignment
from apps.tenants.models import Tenant, TenantStatus
from apps.tenants.services import create_tenant_with_member
from common.exceptions import ConflictError
from common.validators import validate_verification_document

OWNER_RESUBMIT_STATES = {
    VerificationStatus.DRAFT,
    VerificationStatus.MORE_INFO_REQUIRED,
}

ADMIN_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    VerificationStatus.SUBMITTED: {
        VerificationStatus.UNDER_REVIEW,
        VerificationStatus.MORE_INFO_REQUIRED,
        VerificationStatus.APPROVED,
        VerificationStatus.REJECTED,
    },
    VerificationStatus.UNDER_REVIEW: {
        VerificationStatus.MORE_INFO_REQUIRED,
        VerificationStatus.APPROVED,
        VerificationStatus.REJECTED,
    },
    VerificationStatus.MORE_INFO_REQUIRED: {
        VerificationStatus.UNDER_REVIEW,
        VerificationStatus.REJECTED,
    },
    VerificationStatus.APPROVED: {
        VerificationStatus.SUSPENDED,
    },
    VerificationStatus.SUSPENDED: {
        VerificationStatus.APPROVED,
    },
    VerificationStatus.REJECTED: {
        VerificationStatus.UNDER_REVIEW,
    },
}


def _record_status_history(
    *,
    business: BusinessProfile,
    from_status: str,
    to_status: str,
    actor: User,
    notes: str = "",
) -> BusinessVerificationHistory:
    return BusinessVerificationHistory.objects.create(
        tenant=business.tenant,
        business=business,
        from_status=from_status,
        to_status=to_status,
        actor=actor,
        actor_email=actor.email,
        notes=notes,
    )


@transaction.atomic
def register_business(*, owner: User, data: dict, submit_now: bool = False, request=None) -> BusinessProfile:
    """Create a new Tenant, BusinessProfile, initial primary Branch, and owner membership."""
    category = data["category"]
    if not category.is_active:
        raise ValidationError({"category": ["Selected business category is not active."]})

    display_name = data["display_name"].strip()
    legal_name = data["legal_name"].strip()

    tenant, _membership = create_tenant_with_member(
        name=display_name,
        owner=owner,
        actor=owner,
        status=TenantStatus.ACTIVE,
        request=request,
    )

    owner_role = Role.objects.filter(slug="business-owner").first()
    if owner_role is not None:
        UserRoleAssignment.objects.get_or_create(
            user=owner,
            role=owner_role,
            tenant=tenant,
            defaults={"is_active": True, "assigned_by": owner},
        )

    initial_status = VerificationStatus.SUBMITTED if submit_now else VerificationStatus.DRAFT
    business = BusinessProfile.objects.create(
        tenant=tenant,
        owner=owner,
        category=category,
        legal_name=legal_name,
        display_name=display_name,
        description=data.get("description", "").strip(),
        business_type=data.get("business_type", "sole_proprietorship").strip() or "sole_proprietorship",
        registration_number=data.get("registration_number", "").strip(),
        tax_id=data.get("tax_id", "").strip(),
        contact_email=data["contact_email"].strip().lower(),
        contact_phone=data["contact_phone"].strip(),
        website=data.get("website", "").strip(),
        country_code=data.get("country_code", "ET").upper(),
        region=data.get("region", "").strip(),
        city=data.get("city", "").strip(),
        address_line=data.get("address_line", "").strip(),
        postal_code=data.get("postal_code", "").strip(),
        opening_hours=data.get("opening_hours") or {},
        return_policy=data.get("return_policy", "").strip(),
        verification_status=initial_status,
        submitted_at=timezone.now() if submit_now else None,
    )

    # Create a default primary branch representing the main business location.
    Branch.objects.create(
        tenant=tenant,
        business=business,
        name=f"{display_name} — Main Branch",
        code="MAIN",
        phone_number=business.contact_phone,
        email=business.contact_email,
        region=business.region,
        city=business.city,
        address_line=business.address_line,
        opening_hours=business.opening_hours,
        is_primary=True,
        is_active=True,
    )

    _record_status_history(
        business=business,
        from_status="",
        to_status=initial_status,
        actor=owner,
        notes="Business registration created." + (" Submitted for review." if submit_now else " Saved as draft."),
    )
    log_event(
        action="business.registered",
        resource_type="business_profile",
        resource_id=str(business.id),
        actor=owner,
        tenant=tenant,
        outcome="success",
        metadata={"display_name": business.display_name, "status": initial_status},
        request=request,
    )
    return business


@transaction.atomic
def update_business_profile(*, actor: User, business: BusinessProfile, data: dict, request=None) -> BusinessProfile:
    """Update safe business profile fields (never allows altering verification_status directly)."""
    editable_fields = (
        "category",
        "legal_name",
        "display_name",
        "description",
        "business_type",
        "registration_number",
        "tax_id",
        "contact_email",
        "contact_phone",
        "website",
        "region",
        "city",
        "address_line",
        "postal_code",
        "logo",
        "opening_hours",
        "return_policy",
    )
    updated_fields: list[str] = []
    for field in editable_fields:
        if field in data:
            val = data[field]
            if isinstance(val, str):
                val = val.strip()
            setattr(business, field, val)
            updated_fields.append(field)

    if updated_fields:
        updated_fields.append("updated_at")
        business.save(update_fields=updated_fields)
        if "display_name" in updated_fields:
            business.tenant.name = business.display_name
            business.tenant.save(update_fields=["name", "updated_at"])
        log_event(
            action="business.profile_updated",
            resource_type="business_profile",
            resource_id=str(business.id),
            actor=actor,
            tenant=business.tenant,
            outcome="success",
            metadata={"updated_fields": [f for f in updated_fields if f != "updated_at"]},
            request=request,
        )
    return business


@transaction.atomic
def submit_business_for_review(*, actor: User, business: BusinessProfile, notes: str = "", request=None) -> BusinessProfile:
    """Submit a draft or resubmittable business application for platform admin review."""
    business = BusinessProfile.objects.select_for_update().select_related("tenant").get(pk=business.pk)
    if business.verification_status not in OWNER_RESUBMIT_STATES:
        raise ConflictError(
            f"Cannot submit a business in '{business.verification_status}' status."
        )

    previous = business.verification_status
    business.verification_status = VerificationStatus.SUBMITTED
    business.submitted_at = timezone.now()
    business.save(update_fields=["verification_status", "submitted_at", "updated_at"])

    _record_status_history(
        business=business,
        from_status=previous,
        to_status=VerificationStatus.SUBMITTED,
        actor=actor,
        notes=notes.strip() or "Application submitted for administrator review.",
    )
    log_event(
        action="business.submitted",
        resource_type="business_profile",
        resource_id=str(business.id),
        actor=actor,
        tenant=business.tenant,
        outcome="success",
        metadata={"from_status": previous, "to_status": VerificationStatus.SUBMITTED},
        request=request,
    )
    return business


@transaction.atomic
def review_business_status(
    *,
    actor: User,
    business: BusinessProfile,
    target_status: str,
    notes: str = "",
    request=None,
) -> BusinessProfile:
    """Execute a validated platform-admin verification transition."""
    business = BusinessProfile.objects.select_for_update().select_related("tenant").get(pk=business.pk)
    current = business.verification_status
    allowed = ADMIN_ALLOWED_TRANSITIONS.get(current, set())
    if target_status not in allowed:
        raise ConflictError(
            f"Invalid verification transition from '{current}' to '{target_status}'."
        )

    if target_status in {VerificationStatus.REJECTED, VerificationStatus.MORE_INFO_REQUIRED, VerificationStatus.SUSPENDED}:
        if not notes.strip():
            raise ValidationError({"notes": ["Decision notes are required for this action."]})

    business.verification_status = target_status
    business.reviewed_at = timezone.now()
    business.reviewed_by = actor
    business.decision_notes = notes.strip()
    business.save(
        update_fields=["verification_status", "reviewed_at", "reviewed_by", "decision_notes", "updated_at"]
    )

    # Synchronize tenant active/suspended status for immediate enforcement
    if target_status == VerificationStatus.SUSPENDED:
        business.tenant.status = TenantStatus.SUSPENDED
        business.tenant.save(update_fields=["status", "updated_at"])
    elif target_status == VerificationStatus.APPROVED and business.tenant.status != TenantStatus.ACTIVE:
        business.tenant.status = TenantStatus.ACTIVE
        business.tenant.save(update_fields=["status", "updated_at"])

    _record_status_history(
        business=business,
        from_status=current,
        to_status=target_status,
        actor=actor,
        notes=notes.strip(),
    )
    log_event(
        action=f"business.status_{target_status}",
        resource_type="business_profile",
        resource_id=str(business.id),
        actor=actor,
        tenant=business.tenant,
        outcome="success",
        metadata={"from_status": current, "to_status": target_status, "notes": notes.strip()},
        request=request,
    )
    return business


@transaction.atomic
def upload_verification_document(
    *,
    actor: User,
    business: BusinessProfile,
    document_type: str,
    file_obj,
    request=None,
) -> BusinessVerificationDocument:
    """Attach a validated private verification document to a business."""
    validate_verification_document(file_obj)
    safe_original_name = os.path.basename(file_obj.name)[:255]
    doc = BusinessVerificationDocument.objects.create(
        tenant=business.tenant,
        business=business,
        document_type=document_type,
        file=file_obj,
        original_filename=safe_original_name,
        content_type=getattr(file_obj, "content_type", "") or "",
        file_size=getattr(file_obj, "size", 0) or 0,
        status=DocumentStatus.PENDING,
        uploaded_by=actor,
    )
    log_event(
        action="business.document_uploaded",
        resource_type="business_document",
        resource_id=str(doc.id),
        actor=actor,
        tenant=business.tenant,
        outcome="success",
        metadata={"document_type": document_type, "filename": safe_original_name},
        request=request,
    )
    return doc


@transaction.atomic
def review_verification_document(
    *,
    actor: User,
    doc: BusinessVerificationDocument,
    status: str,
    review_notes: str = "",
    request=None,
) -> BusinessVerificationDocument:
    doc.status = status
    doc.review_notes = review_notes.strip()
    doc.save(update_fields=["status", "review_notes", "updated_at"])
    log_event(
        action="business.document_reviewed",
        resource_type="business_document",
        resource_id=str(doc.id),
        actor=actor,
        tenant=doc.tenant,
        outcome="success",
        metadata={"status": status},
        request=request,
    )
    return doc


@transaction.atomic
def create_branch(*, actor: User, business: BusinessProfile, data: dict, request=None) -> Branch:
    """Create a tenant-owned branch, maintaining at most one primary branch per tenant."""
    code = data["code"].strip().upper()
    if Branch.objects.filter(tenant=business.tenant, code=code).exists():
        raise ValidationError({"code": ["A branch with this code already exists for this business."]})

    is_primary = bool(data.get("is_primary", False))
    if is_primary:
        Branch.objects.filter(tenant=business.tenant, is_primary=True).update(is_primary=False)

    branch = Branch.objects.create(
        tenant=business.tenant,
        business=business,
        name=data["name"].strip(),
        code=code,
        phone_number=data.get("phone_number", "").strip(),
        email=data.get("email", "").strip().lower(),
        region=data.get("region", "").strip(),
        city=data.get("city", "").strip(),
        address_line=data.get("address_line", "").strip(),
        opening_hours=data.get("opening_hours") or {},
        is_primary=is_primary,
        is_active=data.get("is_active", True),
    )
    log_event(
        action="branch.created",
        resource_type="branch",
        resource_id=str(branch.id),
        actor=actor,
        tenant=business.tenant,
        outcome="success",
        metadata={"code": branch.code, "name": branch.name},
        request=request,
    )
    return branch


@transaction.atomic
def update_branch(*, actor: User, branch: Branch, data: dict, request=None) -> Branch:
    """Update a tenant-owned branch, enforcing single-primary constraint."""
    if "code" in data:
        new_code = data["code"].strip().upper()
        if (
            Branch.objects.filter(tenant=branch.tenant, code=new_code)
            .exclude(pk=branch.pk)
            .exists()
        ):
            raise ValidationError({"code": ["Another branch already uses this code."]})
        branch.code = new_code

    if data.get("is_primary") is True and not branch.is_primary:
        Branch.objects.filter(tenant=branch.tenant, is_primary=True).exclude(pk=branch.pk).update(
            is_primary=False
        )
        branch.is_primary = True
    elif data.get("is_primary") is False and branch.is_primary:
        raise ValidationError({"is_primary": ["Promote another branch to primary before unsetting this one."]})

    if data.get("is_active") is False and branch.is_primary:
        raise ValidationError({"is_active": ["Cannot deactivate the primary branch."]})

    for field in ("name", "phone_number", "email", "region", "city", "address_line", "opening_hours", "is_active"):
        if field in data:
            val = data[field]
            setattr(branch, field, val.strip() if isinstance(val, str) else val)

    branch.save()
    log_event(
        action="branch.updated",
        resource_type="branch",
        resource_id=str(branch.id),
        actor=actor,
        tenant=branch.tenant,
        outcome="success",
        metadata={"code": branch.code, "is_active": branch.is_active},
        request=request,
    )
    return branch


def assert_business_tenant_match(branch_or_doc, tenant: Tenant) -> None:
    if branch_or_doc.tenant_id != tenant.id:
        raise PermissionDenied("Cross-tenant access is forbidden.")


def create_or_update_category(*, actor: User, data: dict, category: BusinessCategory | None = None, request=None) -> BusinessCategory:
    if category is None:
        cat = BusinessCategory.objects.create(
            name=data["name"].strip(),
            description=data.get("description", "").strip(),
            is_active=data.get("is_active", True),
        )
        action = "business_category.created"
    else:
        for field in ("name", "description", "is_active"):
            if field in data:
                val = data[field]
                setattr(category, field, val.strip() if isinstance(val, str) else val)
        category.save()
        cat = category
        action = "business_category.updated"
    log_event(
        action=action,
        resource_type="business_category",
        resource_id=str(cat.id),
        actor=actor,
        outcome="success",
        metadata={"name": cat.name, "is_active": cat.is_active},
        request=request,
    )
    return cat
