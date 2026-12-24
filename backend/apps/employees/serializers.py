"""Serializers for Phase 2 Employee Management & Invitations."""
from rest_framework import serializers

from apps.businesses.models import Branch
from apps.employees.models import BusinessInvitation, EmployeeProfile
from apps.permissions.models import Role, UserRoleAssignment
from apps.tenants.models import BusinessMembership, MembershipStatus


class BusinessInvitationSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source="role.name", read_only=True)
    role_slug = serializers.CharField(source="role.slug", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default="")
    invited_by_email = serializers.EmailField(source="invited_by.email", read_only=True, default="")

    class Meta:
        model = BusinessInvitation
        fields = [
            "id",
            "tenant",
            "email",
            "role",
            "role_name",
            "role_slug",
            "branch",
            "branch_name",
            "status",
            "invited_by_email",
            "expires_at",
            "accepted_at",
            "created_at",
        ]
        read_only_fields = fields


class CreateInvitationSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    role = serializers.PrimaryKeyRelatedField(queryset=Role.objects.all())
    branch = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.all(),
        required=False,
        allow_null=True,
        default=None,
    )


class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)


class EmployeeListSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    phone_number = serializers.CharField(source="user.phone_number", read_only=True)
    job_title = serializers.SerializerMethodField()
    employee_code = serializers.SerializerMethodField()
    primary_branch_id = serializers.SerializerMethodField()
    primary_branch_name = serializers.SerializerMethodField()
    branch_ids = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()

    class Meta:
        model = BusinessMembership
        fields = [
            "id",
            "tenant",
            "user_id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone_number",
            "status",
            "job_title",
            "employee_code",
            "primary_branch_id",
            "primary_branch_name",
            "branch_ids",
            "roles",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def _get_profile(self, obj: BusinessMembership) -> EmployeeProfile | None:
        return getattr(obj, "employee_profile", None)

    def get_job_title(self, obj: BusinessMembership) -> str:
        p = self._get_profile(obj)
        return p.job_title if p else ""

    def get_employee_code(self, obj: BusinessMembership) -> str:
        p = self._get_profile(obj)
        return p.employee_code if p else ""

    def get_primary_branch_id(self, obj: BusinessMembership) -> str | None:
        p = self._get_profile(obj)
        return str(p.primary_branch_id) if p and p.primary_branch_id else None

    def get_primary_branch_name(self, obj: BusinessMembership) -> str:
        p = self._get_profile(obj)
        return p.primary_branch.name if p and p.primary_branch else ""

    def get_branch_ids(self, obj: BusinessMembership) -> list[str]:
        p = self._get_profile(obj)
        return [str(b.id) for b in p.branches.all()] if p else []

    def get_roles(self, obj: BusinessMembership) -> list[dict[str, str]]:
        assignments = UserRoleAssignment.objects.select_related("role").filter(
            user_id=obj.user_id,
            tenant_id=obj.tenant_id,
            is_active=True,
        )
        return [{"id": str(a.role.id), "slug": a.role.slug, "name": a.role.name} for a in assignments]


class EmployeeUpdateSerializer(serializers.Serializer):
    job_title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    employee_code = serializers.CharField(max_length=40, required=False, allow_blank=True)
    primary_branch = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.all(),
        required=False,
        allow_null=True,
    )
    branches = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.all(),
        many=True,
        required=False,
    )
    hired_at = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    role = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(),
        required=False,
        allow_null=True,
    )


class EmployeeStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            MembershipStatus.ACTIVE,
            MembershipStatus.SUSPENDED,
            MembershipStatus.REVOKED,
        ]
    )
