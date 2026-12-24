"""Order API views for Customer Marketplace, Business Workspace, and Platform Admin."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.views import APIView

from apps.orders.models import Order, SellerOrder
from apps.orders.serializers import (
    CheckoutRequestSerializer,
    CustomerCancelSerializer,
    OrderSerializer,
    SellerOrderSerializer,
    SellerOrderTransitionSerializer,
)
from apps.orders.services import create_checkout_order, transition_seller_order_status
from apps.permissions.drf_permissions import require_permission
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


def _order_queryset():
    return Order.objects.select_related("customer").prefetch_related(
        "seller_orders__business",
        "seller_orders__items",
        "seller_orders__status_history__actor",
        "seller_orders__shipment__delivery_option",
        "seller_orders__shipment__events",
    )


def _seller_order_queryset():
    return SellerOrder.objects.select_related(
        "order",
        "order__customer",
        "business",
        "tenant",
        "branch",
        "shipment__delivery_option",
    ).prefetch_related(
        "items",
        "status_history__actor",
        "shipment__events",
    )


class CustomerCheckoutView(APIView):
    permission_classes = [require_permission("orders.create", allow_platform_override=False)]

    @extend_schema(
        tags=["Orders"],
        request=CheckoutRequestSerializer,
        responses={201: OrderSerializer},
    )
    def post(self, request):
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        header_key = request.headers.get("Idempotency-Key", "")
        idempotency_key = data.get("idempotency_key") or header_key
        delivery_selections = {
            str(k): str(v) for k, v in (data.get("delivery_selections") or {}).items()
        }

        order, created = create_checkout_order(
            user=request.user,
            address_id=data["address_id"],
            idempotency_key=idempotency_key,
            delivery_selections=delivery_selections,
            notes=data.get("notes", ""),
        )
        fresh = _order_queryset().get(id=order.id)
        return success_response(
            OrderSerializer(fresh).data,
            "Checkout completed." if created else "Existing order returned for idempotency key.",
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CustomerOrderListView(APIView):
    permission_classes = [require_permission("orders.view_own", allow_platform_override=False)]

    @extend_schema(tags=["Orders"], responses={200: OrderSerializer(many=True)})
    def get(self, request):
        qs = _order_queryset().filter(customer=request.user).order_by("-created_at")
        return success_response(
            OrderSerializer(qs, many=True).data,
            "Customer orders retrieved.",
        )


class CustomerOrderDetailView(APIView):
    permission_classes = [require_permission("orders.view_own", allow_platform_override=False)]

    @extend_schema(tags=["Orders"], responses={200: OrderSerializer})
    def get(self, request, order_id):
        order = get_object_or_404(_order_queryset(), id=order_id, customer=request.user)
        return success_response(OrderSerializer(order).data, "Order retrieved.")


class CustomerSellerOrderCancelView(APIView):
    permission_classes = [require_permission("orders.view_own", allow_platform_override=False)]

    @extend_schema(
        tags=["Orders"],
        request=CustomerCancelSerializer,
        responses={200: SellerOrderSerializer},
    )
    def post(self, request, seller_order_id):
        seller_order = get_object_or_404(
            _seller_order_queryset(),
            id=seller_order_id,
            order__customer=request.user,
        )
        serializer = CustomerCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = transition_seller_order_status(
            seller_order=seller_order,
            new_status="cancelled",
            actor=request.user,
            reason=serializer.validated_data.get("reason", "Cancelled by customer"),
            is_customer=True,
        )
        fresh = _seller_order_queryset().get(id=updated.id)
        return success_response(SellerOrderSerializer(fresh).data, "Vendor order cancelled.")


class BusinessOrderListView(APIView):
    permission_classes = [require_permission("orders.view", tenant_scoped=True)]

    @extend_schema(tags=["Orders"], responses={200: SellerOrderSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = _seller_order_queryset().filter(tenant=tenant).order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return success_response(
            SellerOrderSerializer(qs, many=True).data,
            "Business orders retrieved.",
        )


class BusinessOrderDetailView(APIView):
    permission_classes = [require_permission("orders.view", tenant_scoped=True)]

    @extend_schema(tags=["Orders"], responses={200: SellerOrderSerializer})
    def get(self, request, seller_order_id):
        tenant = resolve_tenant_context(request, required=True)
        seller_order = get_object_or_404(
            _seller_order_queryset(),
            id=seller_order_id,
            tenant=tenant,
        )
        return success_response(
            SellerOrderSerializer(seller_order).data,
            "Business order retrieved.",
        )


class BusinessOrderTransitionView(APIView):
    permission_classes = [require_permission("orders.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Orders"],
        request=SellerOrderTransitionSerializer,
        responses={200: SellerOrderSerializer},
    )
    def post(self, request, seller_order_id):
        tenant = resolve_tenant_context(request, required=True)
        seller_order = get_object_or_404(
            _seller_order_queryset(),
            id=seller_order_id,
            tenant=tenant,
        )
        serializer = SellerOrderTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = transition_seller_order_status(
            seller_order=seller_order,
            new_status=serializer.validated_data["status"],
            actor=request.user,
            reason=serializer.validated_data.get("reason", ""),
            is_customer=False,
        )
        fresh = _seller_order_queryset().get(id=updated.id)
        return success_response(
            SellerOrderSerializer(fresh).data,
            "Business order status updated.",
        )


class PlatformOrderListView(APIView):
    permission_classes = [require_permission("platform.orders.view")]

    @extend_schema(tags=["Orders"], responses={200: OrderSerializer(many=True)})
    def get(self, request):
        qs = _order_queryset().order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return success_response(
            OrderSerializer(qs[:100], many=True).data,
            "Platform orders retrieved.",
        )
