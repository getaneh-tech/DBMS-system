from django.urls import path

from apps.customers.views import (
    CurrentCustomerProfileView,
    CustomerAddressDetailView,
    CustomerAddressListCreateView,
)

app_name = "customers"

urlpatterns = [
    path("profile/", CurrentCustomerProfileView.as_view(), name="customer-profile"),
    path("addresses/", CustomerAddressListCreateView.as_view(), name="customer-address-list-create"),
    path("addresses/<uuid:pk>/", CustomerAddressDetailView.as_view(), name="customer-address-detail"),
]
