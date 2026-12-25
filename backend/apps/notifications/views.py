from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer
from apps.permissions.drf_permissions import IsActiveAuthenticated
from common.responses import success_response


class MyNotificationListView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(tags=["Notifications"], responses={200: NotificationSerializer(many=True)})
    def get(self, request):
        qs = Notification.objects.filter(user=request.user).order_by("-created_at")[:50]
        return success_response(
            NotificationSerializer(qs, many=True).data,
            "Notifications retrieved.",
        )


class MarkNotificationReadView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(tags=["Notifications"], request=None, responses={200: NotificationSerializer})
    def post(self, request, notification_id):
        notif = get_object_or_404(Notification, id=notification_id, user=request.user)
        if not notif.is_read:
            notif.is_read = True
            notif.save(update_fields=["is_read"])
        return success_response(
            NotificationSerializer(notif).data,
            "Notification marked as read.",
        )


class MarkAllNotificationsReadView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(tags=["Notifications"], request=None, responses={200: dict})
    def post(self, request):
        updated = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return success_response({"marked_read": updated}, "All notifications marked as read.")
