"""PBAC API views."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.authentication.openapi import EffectivePermissionsSerializer
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.permissions.models import Permission, Role
from apps.permissions.serializers import (
    DirectPermissionInputSerializer,
    DirectUserPermissionSerializer,
    PermissionSerializer,
    RoleAssignmentInputSerializer,
    RoleSerializer,
    UserRoleAssignmentSerializer,
)
from apps.permissions.services import (
    assign_direct_permission,
    assign_role_to_user,
    get_effective_permissions,
)
from apps.tenants.context import resolve_tenant_context
from apps.tenants.models import Tenant
from common.responses import success_response


class MyEffectivePermissionsView(APIView):
    """Return effective permissions for the authenticated user (platform and optional active tenant)."""

    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Permissions"],
        summary="Retrieve effective permissions for the current user",
        responses={200: EffectivePermissionsSerializer},
    )
    def get(self, request):
        platform_permissions = sorted(get_effective_permissions(request.user, tenant_id=None))
        active_tenant = resolve_tenant_context(request, required=False)
        tenant_permissions = (
            sorted(get_effective_permissions(request.user, tenant_id=active_tenant.id))
            if active_tenant is not None
            else []
        )
        return success_response(
            data={
                "platform_permissions": platform_permissions,
                "active_tenant_id": str(active_tenant.id) if active_tenant else None,
                "tenant_permissions": tenant_permissions,
            },
            message="Permissions retrieved successfully.",
        )


@extend_schema(tags=["Permissions"], summary="List all permission codes")
class PermissionListView(generics.ListAPIView):
    """List defined permission codes (requires `permissions.assign`)."""

    serializer_class = PermissionSerializer
    permission_classes = [IsActiveAuthenticated, require_permission("permissions.assign")]
    queryset = Permission.objects.all()
    filterset_fields = ["scope"]
    search_fields = ["code", "name"]


@extend_schema(tags=["Permissions"], summary="List or create PBAC roles (requires roles.manage)")
class RoleListCreateView(generics.ListCreateAPIView):
    """List or create roles (requires `roles.manage`)."""

    serializer_class = RoleSerializer
    permission_classes = [IsActiveAuthenticated, require_permission("roles.manage")]
    queryset = Role.objects.prefetch_related("permissions").all()
    filterset_fields = ["scope", "is_system"]
    search_fields = ["name", "slug"]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        return success_response(
            data=RoleSerializer(role).data,
            message="Role created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class RoleAssignView(APIView):
    """Assign a role to a user (enforces `permissions.assign` and prevents escalation)."""

    permission_classes = [
        IsActiveAuthenticated,
        require_permission("permissions.assign", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Permissions"],
        summary="Assign a role to a user globally or within a tenant",
        request=RoleAssignmentInputSerializer,
        responses={
            201: UserRoleAssignmentSerializer,
            403: OpenApiResponse(description="Forbidden or privilege escalation blocked."),
        },
    )
    def post(self, request):
        serializer = RoleAssignmentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        target_user = get_object_or_404(User, pk=data["user_id"])
        role = get_object_or_404(Role, pk=data["role_id"])
        tenant = (
            get_object_or_404(Tenant, pk=data["tenant_id"]) if data["tenant_id"] else None
        )
        assignment = assign_role_to_user(
            actor=request.user,
            target_user=target_user,
            role=role,
            tenant=tenant,
            request=request,
        )
        return success_response(
            data=UserRoleAssignmentSerializer(assignment).data,
            message="Role assigned successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class DirectPermissionAssignView(APIView):
    """Assign or deny a direct user permission (enforces `permissions.assign`)."""

    permission_classes = [
        IsActiveAuthenticated,
        require_permission("permissions.assign", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Permissions"],
        summary="Grant or explicitly deny a direct permission to a user",
        request=DirectPermissionInputSerializer,
        responses={
            201: DirectUserPermissionSerializer,
            403: OpenApiResponse(description="Forbidden or privilege escalation blocked."),
        },
    )
    def post(self, request):
        serializer = DirectPermissionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        target_user = get_object_or_404(User, pk=data["user_id"])
        permission = get_object_or_404(Permission, code=data["permission_code"])
        tenant = (
            get_object_or_404(Tenant, pk=data["tenant_id"]) if data["tenant_id"] else None
        )
        direct = assign_direct_permission(
            actor=request.user,
            target_user=target_user,
            permission=permission,
            effect=data["effect"],
            tenant=tenant,
            request=request,
        )
        return success_response(
            data=DirectUserPermissionSerializer(direct).data,
            message="Direct permission updated successfully.",
            status_code=status.HTTP_201_CREATED,
        )
