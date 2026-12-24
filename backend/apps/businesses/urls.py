from django.urls import path

from apps.businesses.views import (
    AdminBusinessDetailView,
    AdminBusinessListView,
    AdminBusinessReviewActionView,
    AdminDocumentReviewView,
    BranchDetailView,
    BranchListCreateView,
    BusinessCategoryDetailView,
    BusinessCategoryListCreateView,
    BusinessDocumentDownloadView,
    BusinessRegisterView,
    CurrentBusinessDocumentsView,
    CurrentBusinessHistoryView,
    CurrentBusinessProfileView,
    CurrentBusinessSubmitView,
)

app_name = "businesses"

urlpatterns = [
    # Categories
    path("categories/", BusinessCategoryListCreateView.as_view(), name="category-list-create"),
    path("categories/<uuid:pk>/", BusinessCategoryDetailView.as_view(), name="category-detail"),
    # Onboarding
    path("register/", BusinessRegisterView.as_view(), name="business-register"),
    # Current tenant workspace (X-Tenant-ID)
    path("current/", CurrentBusinessProfileView.as_view(), name="current-profile"),
    path("current/submit/", CurrentBusinessSubmitView.as_view(), name="current-submit"),
    path("current/history/", CurrentBusinessHistoryView.as_view(), name="current-history"),
    path("current/documents/", CurrentBusinessDocumentsView.as_view(), name="current-documents"),
    # Private document download & review
    path("documents/<uuid:pk>/download/", BusinessDocumentDownloadView.as_view(), name="document-download"),
    path("documents/<uuid:pk>/review/", AdminDocumentReviewView.as_view(), name="document-review"),
    # Branches (tenant-scoped)
    path("branches/", BranchListCreateView.as_view(), name="branch-list-create"),
    path("branches/<uuid:pk>/", BranchDetailView.as_view(), name="branch-detail"),
    # Platform admin review queue
    path("admin/", AdminBusinessListView.as_view(), name="admin-business-list"),
    path("admin/<uuid:pk>/", AdminBusinessDetailView.as_view(), name="admin-business-detail"),
    path("admin/<uuid:pk>/review/", AdminBusinessReviewActionView.as_view(), name="admin-business-review"),
]
