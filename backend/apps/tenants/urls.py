from django.urls import path

from apps.tenants.views import (
    MyMembershipsListView,
    TenantDetailView,
    TenantListView,
    TenantMembersListView,
)

app_name = "tenants"

urlpatterns = [
    path("", TenantListView.as_view(), name="tenant-list"),
    path("memberships/", MyMembershipsListView.as_view(), name="my-memberships"),
    path("<uuid:pk>/", TenantDetailView.as_view(), name="tenant-detail"),
    path("<uuid:pk>/memberships/", TenantMembersListView.as_view(), name="tenant-members"),
]
