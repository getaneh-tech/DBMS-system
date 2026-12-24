"""Tenant and membership API views with strict server-side isolation."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView

from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.permissions.services import has_permission
from apps.tenants.models import BusinessMembership, Tenant
from apps.tenants.serializers import (
    BusinessMembershipSerializer,
    TenantSerializer,
    TenantUpdateSerializer,
)
from apps.tenants.services import get_user_memberships, update_tenant
from common.responses import success_response


@extend_schema_view(
    get=extend_schema(
        tags=["Tenants"],
        operation_id="tenants_my_memberships_list",
        summary="List the current user's active business memberships",
    )
)
class MyMembershipsListView(generics.ListAPIView):
    """Return the authenticated user's own authorized business memberships."""

    serializer_class = BusinessMembershipSerializer
    permission_classes = [IsActiveAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BusinessMembership.objects.none()
        return get_user_memberships(self.request.user, active_only=True)


@extend_schema(tags=["Tenants"], summary="List all tenants (platform tenants.view)")
class TenantListView(generics.ListAPIView):
    """Platform-wide tenant list (requires platform-level `tenants.view`)."""

    serializer_class = TenantSerializer
    permission_classes = [IsActiveAuthenticated, require_permission("tenants.view")]
    queryset = Tenant.objects.all()
    filterset_fields = ["status"]
    search_fields = ["name", "slug"]
    ordering_fields = ["name", "created_at"]


class TenantDetailView(APIView):
    """Retrieve or update a specific tenant strictly enforcing membership/permissions."""

    permission_classes = [IsActiveAuthenticated]

    def _can_view(self, user, tenant: Tenant) -> bool:
        if has_permission(user, "tenants.view", tenant_id=None):
            return True
        if has_permission(user, "tenants.manage", tenant_id=None):
            return True
        return has_permission(user, "tenants.view", tenant_id=tenant.id)

    def _can_manage(self, user, tenant: Tenant) -> bool:
        if has_permission(user, "tenants.manage", tenant_id=None):
            return True
        return has_permission(user, "tenants.manage", tenant_id=tenant.id)

    @extend_schema(
        tags=["Tenants"],
        summary="Retrieve a tenant (authorized members or platform admins)",
        responses={200: TenantSerializer, 403: OpenApiResponse(description="Forbidden.")},
    )
    def get(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        if not self._can_view(request.user, tenant):
            raise PermissionDenied("You are not authorized to access this business tenant.")
        return success_response(
            data=TenantSerializer(tenant).data,
            message="Tenant retrieved successfully.",
        )

    @extend_schema(
        tags=["Tenants"],
        summary="Update a tenant (requires tenants.manage in scope)",
        request=TenantUpdateSerializer,
        responses={200: TenantSerializer, 403: OpenApiResponse(description="Forbidden.")},
    )
    def patch(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        if not self._can_manage(request.user, tenant):
            raise PermissionDenied("You are not authorized to modify this business tenant.")
        serializer = TenantUpdateSerializer(tenant, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_tenant(
            actor=request.user,
            tenant=tenant,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=TenantSerializer(updated).data,
            message="Tenant updated successfully.",
        )


@extend_schema_view(
    get=extend_schema(
        tags=["Tenants"],
        operation_id="tenants_members_by_tenant_list",
        summary="List memberships belonging to a specific tenant",
    )
)
class TenantMembersListView(generics.ListAPIView):
    """List memberships of a specific tenant strictly restricted to authorized users."""

    serializer_class = BusinessMembershipSerializer
    permission_classes = [IsActiveAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BusinessMembership.objects.none()
        tenant_id = self.kwargs["pk"]
        tenant = get_object_or_404(Tenant, pk=tenant_id)
        user = self.request.user
        allowed = (
            has_permission(user, "tenants.manage", tenant_id=None)
            or has_permission(user, "tenants.view", tenant_id=tenant.id)
            or has_permission(user, "employees.view", tenant_id=tenant.id)
        )
        if not allowed:
            raise PermissionDenied("You are not authorized to view members of this tenant.")
        return BusinessMembership.objects.select_related("tenant", "user").filter(tenant=tenant)
