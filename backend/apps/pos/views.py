from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.views import APIView

from apps.businesses.models import Branch
from apps.permissions.drf_permissions import require_permission
from apps.pos.models import POSSale, POSSession
from apps.pos.serializers import (
    POSSaleCreateSerializer,
    POSSaleSerializer,
    POSSessionCloseSerializer,
    POSSessionOpenSerializer,
    POSSessionSerializer,
)
from apps.pos.services import close_pos_session, create_pos_sale, open_pos_session
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class POSSessionListOpenView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("pos.view", tenant_scoped=True)()]
        return [require_permission("pos.manage_sessions", tenant_scoped=True)()]

    @extend_schema(tags=["POS"], responses={200: POSSessionSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = POSSession.objects.filter(tenant=tenant).select_related("opened_by", "branch")[:50]
        return success_response(POSSessionSerializer(qs, many=True).data, "POS sessions retrieved.")

    @extend_schema(
        tags=["POS"], request=POSSessionOpenSerializer, responses={201: POSSessionSerializer}
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = POSSessionOpenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        branch = (
            get_object_or_404(Branch, id=data["branch_id"], tenant=tenant)
            if data.get("branch_id")
            else None
        )
        session = open_pos_session(
            tenant=tenant,
            cashier=request.user,
            opening_cash=data["opening_cash"],
            branch=branch,
            notes=data.get("notes", ""),
        )
        return success_response(
            POSSessionSerializer(session).data,
            "POS session opened.",
            status_code=status.HTTP_201_CREATED,
        )


class POSSessionCloseView(APIView):
    permission_classes = [require_permission("pos.manage_sessions", tenant_scoped=True)]

    @extend_schema(
        tags=["POS"], request=POSSessionCloseSerializer, responses={200: POSSessionSerializer}
    )
    def post(self, request, session_id):
        tenant = resolve_tenant_context(request, required=True)
        session = get_object_or_404(POSSession, id=session_id, tenant=tenant)
        serializer = POSSessionCloseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        closed = close_pos_session(
            tenant=tenant,
            session=session,
            closing_cash_declared=serializer.validated_data["closing_cash_declared"],
            actor=request.user,
            notes=serializer.validated_data.get("notes", ""),
        )
        return success_response(POSSessionSerializer(closed).data, "POS session closed.")


class POSSaleListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("pos.view", tenant_scoped=True)()]
        return [require_permission("pos.sell", tenant_scoped=True)()]

    @extend_schema(tags=["POS"], responses={200: POSSaleSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = (
            POSSale.objects.filter(tenant=tenant)
            .select_related("cashier", "branch")
            .prefetch_related("items")
            .order_by("-created_at")[:100]
        )
        return success_response(POSSaleSerializer(qs, many=True).data, "POS sales retrieved.")

    @extend_schema(tags=["POS"], request=POSSaleCreateSerializer, responses={201: POSSaleSerializer})
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = POSSaleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        session = (
            get_object_or_404(POSSession, id=data["session_id"], tenant=tenant)
            if data.get("session_id")
            else None
        )
        branch = (
            get_object_or_404(Branch, id=data["branch_id"], tenant=tenant)
            if data.get("branch_id")
            else None
        )
        header_key = request.headers.get("Idempotency-Key", "")
        sale, created = create_pos_sale(
            tenant=tenant,
            cashier=request.user,
            items_data=data["items"],
            tender_method=data["tender_method"],
            discount_amount=data["discount_amount"],
            tax_rate_percent=data["tax_rate_percent"],
            amount_tendered=data.get("amount_tendered"),
            session=session,
            branch=branch,
            customer_name=data.get("customer_name", ""),
            idempotency_key=data.get("idempotency_key") or header_key,
        )
        fresh = (
            POSSale.objects.select_related("cashier", "branch")
            .prefetch_related("items")
            .get(id=sale.id)
        )
        return success_response(
            POSSaleSerializer(fresh).data,
            "POS sale completed." if created else "Existing POS sale returned.",
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
