from django.urls import path

from apps.payments.views import (
    CustomerPaymentInitiateView,
    CustomerPaymentListView,
    PaymentWebhookView,
    PlatformPaymentConfirmView,
    PlatformPaymentListView,
)

urlpatterns = [
    path("initiate/", CustomerPaymentInitiateView.as_view(), name="payments-initiate"),
    path("my/", CustomerPaymentListView.as_view(), name="payments-customer-list"),
    path("webhook/<str:provider>/", PaymentWebhookView.as_view(), name="payments-webhook"),
    path("platform/", PlatformPaymentListView.as_view(), name="payments-platform-list"),
    path(
        "platform/<uuid:payment_id>/confirm/",
        PlatformPaymentConfirmView.as_view(),
        name="payments-platform-confirm",
    ),
]
