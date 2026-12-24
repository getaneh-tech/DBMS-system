from django.urls import path

from apps.deliveries.views import (
    BusinessDeliveryOptionDetailView,
    BusinessDeliveryOptionListCreateView,
    BusinessShipmentUpdateView,
    PublicDeliveryOptionListView,
)

urlpatterns = [
    path("options/", PublicDeliveryOptionListView.as_view(), name="public-delivery-options"),
    path(
        "business/options/",
        BusinessDeliveryOptionListCreateView.as_view(),
        name="business-delivery-options",
    ),
    path(
        "business/options/<uuid:option_id>/",
        BusinessDeliveryOptionDetailView.as_view(),
        name="business-delivery-option-detail",
    ),
    path(
        "business/shipments/<uuid:seller_order_id>/assign/",
        BusinessShipmentUpdateView.as_view(),
        name="business-shipment-assign",
    ),
]
