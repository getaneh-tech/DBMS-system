from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.views import APIView

from apps.orders.models import OrderItem
from apps.permissions.drf_permissions import require_permission
from apps.returns.models import Refund, ReturnRequest
from apps.returns.serializers import (
    RefundProcessSerializer,
    RefundSerializer,
    ReturnReceiveSerializer,
    ReturnRequestCreateSerializer,
    ReturnRequestSerializer,
    ReturnReviewSerializer,
)
from apps.returns.services import (
    create_return_request,
    mark_return_goods_received,
    process_refund,
    seller_review_return,
)
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


def _return_qs():
    return ReturnRequest.objects.select_related(
        "customer",
        "tenant",
        "seller_order",
        "seller_order__business",
        "order_item",
        "refund",
    )


class MyReturnListCreateView(APIView):
    permission_classes = [require_permission("returns.create", allow_platform_override=False)]

    @extend_schema(tags=["Returns"], responses={200: ReturnRequestSerializer(many=True)})
    def get(self, request):
        qs = _return_qs().filter(customer=request.user).order_by("-created_at")
        return success_response(
            ReturnRequestSerializer(qs, many=True).data, "Return requests retrieved."
        )

    @extend_schema(
        tags=["Returns"],
        request=ReturnRequestCreateSerializer,
        responses={201: ReturnRequestSerializer},
    )
    def post(self, request):
        serializer = ReturnRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        order_item = get_object_or_404(OrderItem, id=data["order_item_id"])
        ret = create_return_request(
            customer=request.user,
            order_item=order_item,
            quantity=data["quantity"],
            reason=data["reason"],
            description=data.get("description", ""),
        )
        fresh = _return_qs().get(id=ret.id)
        return success_response(
            ReturnRequestSerializer(fresh).data,
            "Return request submitted.",
            status_code=status.HTTP_201_CREATED,
        )


class BusinessReturnListView(APIView):
    permission_classes = [require_permission("returns.manage", tenant_scoped=True)]

    @extend_schema(tags=["Returns"], responses={200: ReturnRequestSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = _return_qs().filter(tenant=tenant).order_by("-created_at")
        return success_response(
            ReturnRequestSerializer(qs, many=True).data, "Business returns retrieved."
        )


class BusinessReturnReviewView(APIView):
    permission_classes = [require_permission("returns.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Returns"],
        request=ReturnReviewSerializer,
        responses={200: ReturnRequestSerializer},
    )
    def post(self, request, return_id):
        tenant = resolve_tenant_context(request, required=True)
        ret = get_object_or_404(_return_qs(), id=return_id, tenant=tenant)
        serializer = ReturnReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = seller_review_return(
            return_request=ret,
            approve=serializer.validated_data["approve"],
            seller_notes=serializer.validated_data.get("seller_notes", ""),
            actor=request.user,
        )
        fresh = _return_qs().get(id=updated.id)
        return success_response(ReturnRequestSerializer(fresh).data, "Return request reviewed.")


class BusinessReturnReceiveView(APIView):
    permission_classes = [require_permission("returns.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Returns"],
        request=ReturnReceiveSerializer,
        responses={200: ReturnRequestSerializer},
    )
    def post(self, request, return_id):
        tenant = resolve_tenant_context(request, required=True)
        ret = get_object_or_404(_return_qs(), id=return_id, tenant=tenant)
        serializer = ReturnReceiveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated, _ = mark_return_goods_received(
            return_request=ret,
            actor=request.user,
            notes=serializer.validated_data.get("notes", ""),
        )
        fresh = _return_qs().get(id=updated.id)
        return success_response(
            ReturnRequestSerializer(fresh).data,
            "Returned goods received and refund queued.",
        )


class PlatformRefundListView(APIView):
    permission_classes = [require_permission("refunds.manage")]

    @extend_schema(tags=["Returns"], responses={200: RefundSerializer(many=True)})
    def get(self, request):
        qs = Refund.objects.select_related("customer", "return_request").order_by("-created_at")[:100]
        return success_response(RefundSerializer(qs, many=True).data, "Refunds retrieved.")


class PlatformRefundProcessView(APIView):
    permission_classes = [require_permission("refunds.manage")]

    @extend_schema(
        tags=["Returns"],
        request=RefundProcessSerializer,
        responses={200: RefundSerializer},
    )
    def post(self, request, refund_id):
        refund = get_object_or_404(Refund, id=refund_id)
        serializer = RefundProcessSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = process_refund(
            refund=refund,
            complete=serializer.validated_data["complete"],
            provider_reference=serializer.validated_data.get("provider_reference", ""),
            notes=serializer.validated_data.get("notes", ""),
            actor=request.user,
        )
        return success_response(RefundSerializer(updated).data, "Refund processed.")
