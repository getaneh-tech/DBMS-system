from django.urls import path

from apps.returns.views import (
    BusinessReturnListView,
    BusinessReturnReceiveView,
    BusinessReturnReviewView,
    MyReturnListCreateView,
    PlatformRefundListView,
    PlatformRefundProcessView,
)

urlpatterns = [
    path("my/", MyReturnListCreateView.as_view(), name="returns-my"),
    path("business/", BusinessReturnListView.as_view(), name="returns-business"),
    path(
        "business/<uuid:return_id>/review/",
        BusinessReturnReviewView.as_view(),
        name="returns-business-review",
    ),
    path(
        "business/<uuid:return_id>/receive/",
        BusinessReturnReceiveView.as_view(),
        name="returns-business-receive",
    ),
    path("refunds/platform/", PlatformRefundListView.as_view(), name="refunds-platform"),
    path(
        "refunds/platform/<uuid:refund_id>/process/",
        PlatformRefundProcessView.as_view(),
        name="refunds-platform-process",
    ),
]
