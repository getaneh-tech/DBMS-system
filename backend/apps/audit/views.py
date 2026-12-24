from drf_spectacular.utils import extend_schema
from rest_framework import generics

from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.permissions.services import has_permission
from apps.tenants.context import resolve_tenant_context


@extend_schema(tags=["Audit"], summary="List audit logs (platform or active tenant scope)")
class AuditLogListView(generics.ListAPIView):
    """List audit logs scoped to platform or authorized active tenant."""

    serializer_class = AuditLogSerializer
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("audit.view", tenant_scoped=True),
    ]
    filterset_fields = ["action", "resource_type", "outcome", "tenant"]
    search_fields = ["actor_email", "action", "resource_id"]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return AuditLog.objects.none()
        user = self.request.user
        qs = AuditLog.objects.select_related("actor", "tenant")
        if has_permission(user, "audit.view", tenant_id=None):
            tenant = resolve_tenant_context(self.request, required=False)
            return qs.filter(tenant=tenant) if tenant is not None else qs
        tenant = resolve_tenant_context(self.request, required=True)
        return qs.filter(tenant=tenant)
