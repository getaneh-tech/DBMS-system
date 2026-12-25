from django.urls import path

from apps.engagement.views import (
    BusinessComplaintListView,
    BusinessComplaintRespondView,
    MyComplaintListCreateView,
    MyFavoriteDeleteView,
    MyFavoriteListCreateView,
    PlatformComplaintListView,
    PlatformComplaintResolveView,
    ProductReviewListCreateView,
    ReviewModerateView,
)

urlpatterns = [
    path("favorites/", MyFavoriteListCreateView.as_view(), name="favorites-list-create"),
    path("favorites/<uuid:product_id>/", MyFavoriteDeleteView.as_view(), name="favorites-delete"),
    path(
        "products/<uuid:product_id>/reviews/",
        ProductReviewListCreateView.as_view(),
        name="product-reviews",
    ),
    path(
        "reviews/<uuid:review_id>/moderate/",
        ReviewModerateView.as_view(),
        name="review-moderate",
    ),
    path("complaints/my/", MyComplaintListCreateView.as_view(), name="complaints-my"),
    path("complaints/business/", BusinessComplaintListView.as_view(), name="complaints-business"),
    path(
        "complaints/business/<uuid:complaint_id>/respond/",
        BusinessComplaintRespondView.as_view(),
        name="complaints-business-respond",
    ),
    path("complaints/platform/", PlatformComplaintListView.as_view(), name="complaints-platform"),
    path(
        "complaints/platform/<uuid:complaint_id>/resolve/",
        PlatformComplaintResolveView.as_view(),
        name="complaints-platform-resolve",
    ),
]
