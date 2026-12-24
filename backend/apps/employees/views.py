"""API views for tenant-scoped employee management and invitations."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.views import APIView

from apps.employees.models import BusinessInvitation
from apps.employees.serializers import (
    AcceptInvitationSerializer,
    BusinessInvitationSerializer,
    CreateInvitationSerializer,
    EmployeeListSerializer,
    EmployeeStatusUpdateSerializer,
    EmployeeUpdateSerializer,
)
from apps.employees.services import (
    accept_invitation,
    create_invitation,
    revoke_invitation,
    update_employee,
    update_employee_membership_status,
)
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.permissions.models import PermissionScope, Role
from apps.permissions.serializers import RoleSerializer
from apps.tenants.context import resolve_tenant_context
from apps.tenants.models import BusinessMembership
from common.responses import success_response


@extend_schema_view(
    get=extend_schema(tags=["Employees"], summary="List tenant employees (employees.view)")
)
class EmployeeListView(generics.ListAPIView):
    serializer_class = EmployeeListSerializer
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("employees.view", tenant_scoped=True),
    ]
    filterset_fields = ["status"]
    search_fields = ["user__email", "user__first_name", "user__last_name", "employee_profile__employee_code"]
    ordering_fields = ["created_at", "user__email"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BusinessMembership.objects.none()
        tenant = resolve_tenant_context(self.request, required=True)
        return (
            BusinessMembership.objects.select_related("user", "employee_profile", "employee_profile__primary_branch")
            .prefetch_related("employee_profile__branches")
            .filter(tenant=tenant)
        )


class EmployeeDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("employees.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("employees.update", tenant_scoped=True)()]

    def _get_membership(self, request, pk) -> BusinessMembership:
        tenant = resolve_tenant_context(request, required=True)
        return get_object_or_404(
            BusinessMembership.objects.select_related("user", "employee_profile", "employee_profile__primary_branch")
            .prefetch_related("employee_profile__branches"),
            pk=pk,
            tenant=tenant,
        )

    @extend_schema(tags=["Employees"], summary="Retrieve a tenant employee", responses={200: EmployeeListSerializer})
    def get(self, request, pk):
        membership = self._get_membership(request, pk)
        return success_response(
            data=EmployeeListSerializer(membership).data,
            message="Employee retrieved successfully.",
        )

    @extend_schema(
        tags=["Employees"],
        summary="Update employee profile, branches, or tenant role",
        request=EmployeeUpdateSerializer,
        responses={200: EmployeeListSerializer},
    )
    def patch(self, request, pk):
        tenant = resolve_tenant_context(request, required=True)
        membership = self._get_membership(request, pk)
        serializer = EmployeeUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        update_employee(
            actor=request.user,
            tenant=tenant,
            membership=membership,
            data=serializer.validated_data,
            request=request,
        )
        refreshed = self._get_membership(request, pk)
        return success_response(
            data=EmployeeListSerializer(refreshed).data,
            message="Employee updated successfully.",
        )


class EmployeeStatusView(APIView):
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("employees.suspend", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Employees"],
        summary="Suspend, reactivate, or revoke an employee's tenant membership",
        request=EmployeeStatusUpdateSerializer,
        responses={200: EmployeeListSerializer},
    )
    def post(self, request, pk):
        tenant = resolve_tenant_context(request, required=True)
        membership = get_object_or_404(BusinessMembership.objects.select_related("user"), pk=pk, tenant=tenant)
        serializer = EmployeeStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        update_employee_membership_status(
            actor=request.user,
            tenant=tenant,
            membership=membership,
            new_status=serializer.validated_data["status"],
            request=request,
        )
        return success_response(
            data=EmployeeListSerializer(membership).data,
            message=f"Employee membership updated to '{membership.status}'.",
        )


@extend_schema_view(
    get=extend_schema(tags=["Employees"], summary="List tenant employee invitations"),
    post=extend_schema(
        tags=["Employees"],
        summary="Invite an employee by email with a tenant role and optional branch",
        request=CreateInvitationSerializer,
        responses={201: BusinessInvitationSerializer},
    ),
)
class InvitationListCreateView(generics.ListCreateAPIView):
    serializer_class = BusinessInvitationSerializer
    filterset_fields = ["status"]
    search_fields = ["email"]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("employees.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("employees.invite", tenant_scoped=True)()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BusinessInvitation.objects.none()
        tenant = resolve_tenant_context(self.request, required=True)
        return BusinessInvitation.objects.select_related("role", "branch", "invited_by").filter(tenant=tenant)

    def create(self, request, *args, **kwargs):
        tenant = resolve_tenant_context(request, required=True)
        serializer = CreateInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation, _raw_token = create_invitation(
            actor=request.user,
            tenant=tenant,
            email=serializer.validated_data["email"],
            role=serializer.validated_data["role"],
            branch=serializer.validated_data.get("branch"),
            request=request,
        )
        return success_response(
            data=BusinessInvitationSerializer(invitation).data,
            message="Employee invitation sent successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class InvitationRevokeView(APIView):
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("employees.invite", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Employees"],
        summary="Revoke a pending tenant invitation",
        request=None,
        responses={200: BusinessInvitationSerializer},
    )
    def post(self, request, pk):
        tenant = resolve_tenant_context(request, required=True)
        invitation = get_object_or_404(BusinessInvitation, pk=pk, tenant=tenant)
        updated = revoke_invitation(actor=request.user, tenant=tenant, invitation=invitation, request=request)
        return success_response(
            data=BusinessInvitationSerializer(updated).data,
            message="Invitation revoked successfully.",
        )


class InvitationAcceptView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Employees"],
        summary="Accept a business employee invitation using a one-time token",
        request=AcceptInvitationSerializer,
        responses={200: EmployeeListSerializer, 403: OpenApiResponse(description="Email mismatch.")},
    )
    def post(self, request):
        serializer = AcceptInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership, _profile = accept_invitation(
            user=request.user,
            raw_token=serializer.validated_data["token"],
            request=request,
        )
        return success_response(
            data=EmployeeListSerializer(membership).data,
            message="Invitation accepted. Welcome to the team!",
        )


@extend_schema_view(
    get=extend_schema(
        tags=["Employees"],
        summary="List tenant-scoped roles assignable inside the active business",
    )
)
class TenantAssignableRolesView(generics.ListAPIView):
    serializer_class = RoleSerializer
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("employees.view", tenant_scoped=True),
    ]

    def get_queryset(self):
        return Role.objects.prefetch_related("permissions").filter(scope=PermissionScope.TENANT)
