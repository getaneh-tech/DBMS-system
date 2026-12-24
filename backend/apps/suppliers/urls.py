from django.urls import path

from apps.suppliers.views import (
    PurchaseOrderListCreateView,
    PurchaseOrderPaymentView,
    PurchaseOrderReceiveView,
    SupplierDetailView,
    SupplierListCreateView,
)

urlpatterns = [
    path("", SupplierListCreateView.as_view(), name="suppliers-list-create"),
    path("<uuid:supplier_id>/", SupplierDetailView.as_view(), name="suppliers-detail"),
    path("purchase-orders/", PurchaseOrderListCreateView.as_view(), name="purchase-orders-list-create"),
    path(
        "purchase-orders/<uuid:po_id>/receive/",
        PurchaseOrderReceiveView.as_view(),
        name="purchase-orders-receive",
    ),
    path(
        "purchase-orders/<uuid:po_id>/pay/",
        PurchaseOrderPaymentView.as_view(),
        name="purchase-orders-pay",
    ),
]
