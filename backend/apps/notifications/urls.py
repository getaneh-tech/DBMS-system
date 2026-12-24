from django.urls import path

from apps.notifications.views import MarkNotificationReadView, MyNotificationListView

urlpatterns = [
    path("", MyNotificationListView.as_view(), name="notifications-list"),
    path("<uuid:notification_id>/read/", MarkNotificationReadView.as_view(), name="notifications-read"),
]
