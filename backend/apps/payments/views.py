"""Payment API views for customers, signed provider webhooks, and platform admins."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.serializers import PaymentInitiateSerializer, PaymentSerializer
from apps.payments.services import (
    confirm_manual_payment,
    initiate_order_payment,
    process_payment_webhook,
)
from apps.permissions.drf_permissions import require_permission
from common.responses import success_response


class CustomerPaymentInitiateView(APIView):
    permission_classes = [require_permission("orders.create", allow_platform_override=False)]

    @extend_schema(
        tags=["Payments"],
        request=PaymentInitiateSerializer,
        responses={201: PaymentSerializer},
    )
    def post(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = get_object_or_404(Order, id=data["order_id"], customer=request.user)
        header_key = request.headers.get("Idempotency-Key", "")
        payment, created = initiate_order_payment(
            order=order,
            customer=request.user,
            provider=data["provider"],
            idempotency_key=data.get("idempotency_key") or header_key,
        )
        return success_response(
            PaymentSerializer(payment).data,
            "Payment initiated." if created else "Existing payment returned.",
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CustomerPaymentListView(APIView):
    permission_classes = [require_permission("orders.view_own", allow_platform_override=False)]

    @extend_schema(tags=["Payments"], responses={200: PaymentSerializer(many=True)})
    def get(self, request):
        qs = (
            Payment.objects.filter(customer=request.user)
            .select_related("order", "customer")
            .order_by("-created_at")
        )
        return success_response(PaymentSerializer(qs, many=True).data, "Customer payments retrieved.")


class PaymentWebhookView(APIView):
    """HMAC-SHA256 verified webhook endpoint for external payment providers."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(tags=["Payments"], request=dict, responses={200: dict})
    def post(self, request, provider: str):
        signature = request.headers.get("X-Payment-Signature", "")
        event, created = process_payment_webhook(
            provider=provider,
            raw_body=request.body,
            payload=request.data if isinstance(request.data, dict) else {},
            signature_header=signature,
        )
        return success_response(
            {
                "event_id": event.event_id,
                "payment_id": str(event.payment_id) if event.payment_id else None,
                "processed": True,
                "duplicate": not created,
            },
            "Webhook processed.",
        )


class PlatformPaymentListView(APIView):
    permission_classes = [require_permission("payments.view")]

    @extend_schema(tags=["Payments"], responses={200: PaymentSerializer(many=True)})
    def get(self, request):
        qs = Payment.objects.select_related("order", "customer").order_by("-created_at")[:100]
        return success_response(PaymentSerializer(qs, many=True).data, "Platform payments retrieved.")


class PlatformPaymentConfirmView(APIView):
    permission_classes = [require_permission("payments.manage")]

    @extend_schema(tags=["Payments"], request=None, responses={200: PaymentSerializer})
    def post(self, request, payment_id):
        payment = get_object_or_404(Payment, id=payment_id)
        updated = confirm_manual_payment(payment=payment, actor=request.user)
        return success_response(PaymentSerializer(updated).data, "Payment confirmed.")
