from django.urls import path

from apps.products.views import (
    AdminProductListView,
    AdminProductModerateView,
    PublicBusinessStorefrontView,
    PublicProductDetailView,
    PublicProductListView,
    TenantProductDetailView,
    TenantProductImageDeleteView,
    TenantProductImageUploadView,
    TenantProductListCreateView,
    TenantProductPublishView,
)

app_name = "products"

urlpatterns = [
    # Tenant-scoped Business Workspace endpoints
    path("", TenantProductListCreateView.as_view(), name="tenant-product-list-create"),
    path("<uuid:pk>/", TenantProductDetailView.as_view(), name="tenant-product-detail"),
    path("<uuid:pk>/publish/", TenantProductPublishView.as_view(), name="tenant-product-publish"),
    path("<uuid:pk>/images/", TenantProductImageUploadView.as_view(), name="tenant-product-image-upload"),
    path("images/<uuid:pk>/", TenantProductImageDeleteView.as_view(), name="tenant-product-image-delete"),
    # Public Marketplace Discovery endpoints
    path("marketplace/", PublicProductListView.as_view(), name="public-product-list"),
    path("marketplace/<uuid:pk>/", PublicProductDetailView.as_view(), name="public-product-detail"),
    path("marketplace/businesses/<uuid:pk>/", PublicBusinessStorefrontView.as_view(), name="public-business-storefront"),
    # Platform Admin Moderation endpoints
    path("admin/", AdminProductListView.as_view(), name="admin-product-list"),
    path("admin/<uuid:pk>/moderate/", AdminProductModerateView.as_view(), name="admin-product-moderate"),
]
