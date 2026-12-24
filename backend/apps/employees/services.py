"""Tenant-scoped employee invitation, assignment, and lifecycle services."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.authentication.tokens import hash_token
from apps.businesses.models import Branch
from apps.employees.models import BusinessInvitation, EmployeeProfile, InvitationStatus
from apps.permissions.models import PermissionScope, Role, UserRoleAssignment
from apps.permissions.services import get_effective_permissions, has_permission
from apps.tenants.models import BusinessMembership, MembershipStatus, Tenant
from common.exceptions import ConflictError


def _validate_tenant_role(actor: User, tenant: Tenant, role: Role) -> None:
    if role.scope != PermissionScope.TENANT:
        raise PermissionDenied("Only tenant-scoped roles may be assigned to business employees.")
    if not has_permission(actor, "roles.manage", tenant_id=None):
        role_perms = set(role.permissions.values_list("code", flat=True))
        actor_perms = get_effective_permissions(actor, tenant_id=tenant.id)
        if role_perms - actor_perms:
            raise PermissionDenied(
                "You cannot assign a role containing permissions you do not hold in this tenant."
            )


def _validate_same_tenant_branch(branch: Branch | None, tenant: Tenant) -> None:
    if branch is not None and branch.tenant_id != tenant.id:
        raise ValidationError({"branch": ["Selected branch does not belong to this business tenant."]})


@transaction.atomic
def create_invitation(
    *,
    actor: User,
    tenant: Tenant,
    email: str,
    role: Role,
    branch: Branch | None = None,
    request=None,
) -> tuple[BusinessInvitation, str]:
    """Create a pending hashed single-use employee invitation and send notification email."""
    normalized_email = email.strip().lower()
    _validate_tenant_role(actor, tenant, role)
    _validate_same_tenant_branch(branch, tenant)

    already_member = BusinessMembership.objects.filter(
        tenant=tenant,
        user__email__iexact=normalized_email,
        status=MembershipStatus.ACTIVE,
    ).exists()
    if already_member:
        raise ConflictError("This user is already an active member of this business.")

    # Revoke any earlier pending invitation for the same email/tenant cleanly
    BusinessInvitation.objects.filter(
        tenant=tenant,
        email__iexact=normalized_email,
        status=InvitationStatus.PENDING,
    ).update(status=InvitationStatus.REVOKED, updated_at=timezone.now())

    raw_token = secrets.token_urlsafe(32)
    invitation = BusinessInvitation.objects.create(
        tenant=tenant,
        email=normalized_email,
        role=role,
        branch=branch,
        token_hash=hash_token(raw_token),
        status=InvitationStatus.PENDING,
        invited_by=actor,
        expires_at=timezone.now() + timedelta(days=settings.INVITATION_TOKEN_TTL_DAYS),
    )

    invite_url = f"{settings.BUSINESS_FRONTEND_URL}/accept-invitation?token={raw_token}"
    send_mail(
        subject=f"You are invited to join {tenant.name} on DBMS",
        message=(
            f"You have been invited to join {tenant.name} as {role.name}. "
            f"Accept your invitation here: {invite_url}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[normalized_email],
        fail_silently=True,
    )
    log_event(
        action="employee.invited",
        resource_type="business_invitation",
        resource_id=str(invitation.id),
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={"email": normalized_email, "role_slug": role.slug},
        request=request,
    )
    return invitation, raw_token


@transaction.atomic
def revoke_invitation(*, actor: User, tenant: Tenant, invitation: BusinessInvitation, request=None) -> BusinessInvitation:
    if invitation.tenant_id != tenant.id:
        raise PermissionDenied("Cross-tenant access is forbidden.")
    if invitation.status != InvitationStatus.PENDING:
        raise ConflictError("Only pending invitations can be revoked.")
    invitation.status = InvitationStatus.REVOKED
    invitation.save(update_fields=["status", "updated_at"])
    log_event(
        action="employee.invitation_revoked",
        resource_type="business_invitation",
        resource_id=str(invitation.id),
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={"email": invitation.email},
        request=request,
    )
    return invitation


def accept_invitation(*, user: User, raw_token: str, request=None) -> tuple[BusinessMembership, EmployeeProfile]:
    """Accept an invitation token for the matching authenticated user."""
    expired_error: str | None = None
    with transaction.atomic():
        invitation = (
            BusinessInvitation.objects.select_for_update(of=("self",))
            .select_related("tenant", "role", "branch")
            .filter(token_hash=hash_token(raw_token))
            .first()
        )
        if invitation is None:
            raise ValidationError({"token": ["Invitation link is invalid."]})

        if invitation.status == InvitationStatus.PENDING and timezone.now() >= invitation.expires_at:
            invitation.status = InvitationStatus.EXPIRED
            invitation.save(update_fields=["status", "updated_at"])
            expired_error = "Invitation link has expired."
        elif not invitation.is_usable:
            raise ValidationError({"token": ["Invitation link is no longer valid."]})
        elif user.email.strip().lower() != invitation.email.strip().lower():
            raise PermissionDenied("This invitation was sent to a different email address.")
        else:
            membership, _created = BusinessMembership.objects.update_or_create(
                user=user,
                tenant=invitation.tenant,
                defaults={"status": MembershipStatus.ACTIVE},
            )

            profile, _prof_created = EmployeeProfile.objects.get_or_create(
                membership=membership,
                defaults={
                    "tenant": invitation.tenant,
                    "primary_branch": invitation.branch,
                    "hired_at": timezone.now().date(),
                },
            )
            if invitation.branch is not None:
                profile.branches.add(invitation.branch)
                if profile.primary_branch_id is None:
                    profile.primary_branch = invitation.branch
                    profile.save(update_fields=["primary_branch", "updated_at"])

            UserRoleAssignment.objects.update_or_create(
                user=user,
                role=invitation.role,
                tenant=invitation.tenant,
                defaults={"is_active": True, "assigned_by": invitation.invited_by},
            )

            invitation.status = InvitationStatus.ACCEPTED
            invitation.accepted_by = user
            invitation.accepted_at = timezone.now()
            invitation.save(update_fields=["status", "accepted_by", "accepted_at", "updated_at"])

            log_event(
                action="employee.invitation_accepted",
                resource_type="business_invitation",
                resource_id=str(invitation.id),
                actor=user,
                tenant=invitation.tenant,
                outcome="success",
                metadata={"role_slug": invitation.role.slug},
                request=request,
            )
            return membership, profile

    raise ValidationError({"token": [expired_error or "Invitation link has expired."]})


@transaction.atomic
def update_employee(
    *,
    actor: User,
    tenant: Tenant,
    membership: BusinessMembership,
    data: dict,
    request=None,
) -> EmployeeProfile:
    """Update employee profile, branch assignments, and optional tenant role."""
    if membership.tenant_id != tenant.id:
        raise PermissionDenied("Cross-tenant access is forbidden.")

    profile, _ = EmployeeProfile.objects.get_or_create(
        membership=membership,
        defaults={"tenant": tenant},
    )

    if "employee_code" in data:
        code = data["employee_code"].strip().upper()
        if (
            code
            and EmployeeProfile.objects.filter(tenant=tenant, employee_code=code)
            .exclude(pk=profile.pk)
            .exists()
        ):
            raise ValidationError({"employee_code": ["Another employee already uses this code."]})
        profile.employee_code = code

    if "primary_branch" in data:
        primary_branch = data["primary_branch"]
        _validate_same_tenant_branch(primary_branch, tenant)
        profile.primary_branch = primary_branch
        if primary_branch is not None:
            profile.branches.add(primary_branch)

    if "branches" in data:
        branches = list(data["branches"])
        for branch in branches:
            _validate_same_tenant_branch(branch, tenant)
        profile.branches.set(branches)

    for field in ("job_title", "hired_at", "notes"):
        if field in data:
            val = data[field]
            setattr(profile, field, val.strip() if isinstance(val, str) else val)

    profile.save()

    if "role" in data and data["role"] is not None:
        role = data["role"]
        _validate_tenant_role(actor, tenant, role)
        UserRoleAssignment.objects.update_or_create(
            user=membership.user,
            role=role,
            tenant=tenant,
            defaults={"is_active": True, "assigned_by": actor},
        )

    log_event(
        action="employee.updated",
        resource_type="employee_profile",
        resource_id=str(profile.id),
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={"target_user_id": str(membership.user_id)},
        request=request,
    )
    return profile


@transaction.atomic
def update_employee_membership_status(
    *,
    actor: User,
    tenant: Tenant,
    membership: BusinessMembership,
    new_status: str,
    request=None,
) -> BusinessMembership:
    """Suspend, reactivate, or revoke an employee's membership strictly within `tenant`."""
    if membership.tenant_id != tenant.id:
        raise PermissionDenied("Cross-tenant access is forbidden.")
    if membership.user_id == actor.id and new_status != MembershipStatus.ACTIVE:
        raise ValidationError({"status": ["You cannot suspend or revoke your own membership."]})

    membership.status = new_status
    membership.save(update_fields=["status", "updated_at"])

    if new_status in {MembershipStatus.SUSPENDED, MembershipStatus.REVOKED}:
        UserRoleAssignment.objects.filter(
            user=membership.user,
            tenant=tenant,
            is_active=True,
        ).update(is_active=False)
    elif new_status == MembershipStatus.ACTIVE:
        UserRoleAssignment.objects.filter(
            user=membership.user,
            tenant=tenant,
            is_active=False,
        ).update(is_active=True)

    log_event(
        action=f"employee.membership_{new_status}",
        resource_type="business_membership",
        resource_id=str(membership.id),
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={"target_user_id": str(membership.user_id), "status": new_status},
        request=request,
    )
    return membership
