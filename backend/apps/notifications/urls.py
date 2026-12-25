from django.urls import path

from apps.notifications.views import (
    MarkAllNotificationsReadView,
    MarkNotificationReadView,
    MyNotificationListView,
)

urlpatterns = [
    path("", MyNotificationListView.as_view(), name="notifications-list"),
    path("read-all/", MarkAllNotificationsReadView.as_view(), name="notifications-read-all"),
    path("<uuid:notification_id>/read/", MarkNotificationReadView.as_view(), name="notifications-read"),
]
