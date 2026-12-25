from django.urls import path

from apps.platform.views import (
    BusinessSubscriptionAssignView,
    BusinessSubscriptionListView,
    CommissionRecordListView,
    CommissionRecordSettleView,
    CommissionRuleListCreateView,
    MyTenantSubscriptionView,
    PlatformAnalyticsExportView,
    PlatformAnalyticsView,
    PlatformDisputeListCreateView,
    PlatformDisputeResolveView,
    PlatformSettingView,
    SubscriptionPlanDetailView,
    SubscriptionPlanListCreateView,
)

urlpatterns = [
    path("analytics/", PlatformAnalyticsView.as_view(), name="platform-analytics"),
    path("analytics/export/", PlatformAnalyticsExportView.as_view(), name="platform-analytics-export"),
    path("settings/", PlatformSettingView.as_view(), name="platform-settings"),
    path("disputes/", PlatformDisputeListCreateView.as_view(), name="platform-disputes"),
    path(
        "disputes/<uuid:dispute_id>/resolve/",
        PlatformDisputeResolveView.as_view(),
        name="platform-dispute-resolve",
    ),
    path("commissions/rules/", CommissionRuleListCreateView.as_view(), name="platform-commission-rules"),
    path("commissions/records/", CommissionRecordListView.as_view(), name="platform-commission-records"),
    path(
        "commissions/records/<uuid:record_id>/settle/",
        CommissionRecordSettleView.as_view(),
        name="platform-commission-settle",
    ),
    path("subscriptions/plans/", SubscriptionPlanListCreateView.as_view(), name="platform-sub-plans"),
    path(
        "subscriptions/plans/<uuid:plan_id>/",
        SubscriptionPlanDetailView.as_view(),
        name="platform-sub-plan-detail",
    ),
    path("subscriptions/", BusinessSubscriptionListView.as_view(), name="platform-subscriptions"),
    path(
        "subscriptions/assign/",
        BusinessSubscriptionAssignView.as_view(),
        name="platform-subscription-assign",
    ),
    path("subscriptions/my/", MyTenantSubscriptionView.as_view(), name="platform-subscription-my"),
]
