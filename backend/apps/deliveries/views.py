"""Delivery options and shipment tracking API views."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.deliveries.models import DeliveryOption, Shipment
from apps.deliveries.serializers import (
    DeliveryOptionSerializer,
    ShipmentSerializer,
    ShipmentUpdateSerializer,
)
from apps.deliveries.services import update_shipment_tracking
from apps.orders.models import SellerOrder
from apps.permissions.drf_permissions import require_permission
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class PublicDeliveryOptionListView(APIView):
    """List active delivery options for a vendor (or list of tenant_ids) at checkout."""

    permission_classes = [AllowAny]

    @extend_schema(tags=["Deliveries"], responses={200: DeliveryOptionSerializer(many=True)})
    def get(self, request):
        tenant_id = request.query_params.get("tenant_id")
        qs = DeliveryOption.objects.filter(is_active=True)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return success_response(
            DeliveryOptionSerializer(qs.order_by("fee", "name"), many=True).data,
            "Delivery options retrieved.",
        )


class BusinessDeliveryOptionListCreateView(APIView):
    permission_classes = [require_permission("deliveries.manage", tenant_scoped=True)]

    @extend_schema(tags=["Deliveries"], responses={200: DeliveryOptionSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = DeliveryOption.objects.filter(tenant=tenant).order_by("fee", "name")
        return success_response(
            DeliveryOptionSerializer(qs, many=True).data,
            "Tenant delivery options retrieved.",
        )

    @extend_schema(
        tags=["Deliveries"],
        request=DeliveryOptionSerializer,
        responses={201: DeliveryOptionSerializer},
    )
    def post(self, request):
        tenant = resolve_tenant_context(request, required=True)
        serializer = DeliveryOptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        option = serializer.save(tenant=tenant)
        return success_response(
            DeliveryOptionSerializer(option).data,
            "Delivery option created.",
            status_code=201,
        )


class BusinessDeliveryOptionDetailView(APIView):
    permission_classes = [require_permission("deliveries.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Deliveries"],
        request=DeliveryOptionSerializer,
        responses={200: DeliveryOptionSerializer},
    )
    def patch(self, request, option_id):
        tenant = resolve_tenant_context(request, required=True)
        option = get_object_or_404(DeliveryOption, id=option_id, tenant=tenant)
        serializer = DeliveryOptionSerializer(option, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            DeliveryOptionSerializer(option).data,
            "Delivery option updated.",
        )


class BusinessShipmentUpdateView(APIView):
    permission_classes = [require_permission("deliveries.manage", tenant_scoped=True)]

    @extend_schema(
        tags=["Deliveries"],
        request=ShipmentUpdateSerializer,
        responses={200: ShipmentSerializer},
    )
    def post(self, request, seller_order_id):
        tenant = resolve_tenant_context(request, required=True)
        seller_order = get_object_or_404(SellerOrder, id=seller_order_id, tenant=tenant)
        shipment = get_object_or_404(Shipment, seller_order=seller_order)

        serializer = ShipmentUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_shipment_tracking(
            shipment=shipment,
            actor=request.user,
            **serializer.validated_data,
        )
        return success_response(
            ShipmentSerializer(updated).data,
            "Shipment tracking updated.",
        )
