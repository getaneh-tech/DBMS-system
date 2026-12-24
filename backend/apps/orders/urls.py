from django.urls import path

from apps.orders.views import (
    BusinessOrderDetailView,
    BusinessOrderListView,
    BusinessOrderTransitionView,
    CustomerCheckoutView,
    CustomerOrderDetailView,
    CustomerOrderListView,
    CustomerSellerOrderCancelView,
    PlatformOrderListView,
)

urlpatterns = [
    path("checkout/", CustomerCheckoutView.as_view(), name="orders-checkout"),
    path("my/", CustomerOrderListView.as_view(), name="orders-customer-list"),
    path("my/<uuid:order_id>/", CustomerOrderDetailView.as_view(), name="orders-customer-detail"),
    path(
        "my/vendor-orders/<uuid:seller_order_id>/cancel/",
        CustomerSellerOrderCancelView.as_view(),
        name="orders-customer-cancel-vendor",
    ),
    path("business/", BusinessOrderListView.as_view(), name="orders-business-list"),
    path(
        "business/<uuid:seller_order_id>/",
        BusinessOrderDetailView.as_view(),
        name="orders-business-detail",
    ),
    path(
        "business/<uuid:seller_order_id>/transition/",
        BusinessOrderTransitionView.as_view(),
        name="orders-business-transition",
    ),
    path("platform/", PlatformOrderListView.as_view(), name="orders-platform-list"),
]
