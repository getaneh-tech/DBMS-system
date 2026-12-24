from django.urls import path

from apps.categories.views import (
    AdminProductCategoryDetailView,
    AdminProductCategoryListCreateView,
    PublicProductCategoryListView,
)

app_name = "categories"

urlpatterns = [
    path("", PublicProductCategoryListView.as_view(), name="public-category-list"),
    path("admin/", AdminProductCategoryListCreateView.as_view(), name="admin-category-list-create"),
    path("admin/<uuid:pk>/", AdminProductCategoryDetailView.as_view(), name="admin-category-detail"),
]
