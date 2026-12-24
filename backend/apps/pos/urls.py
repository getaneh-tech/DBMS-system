from django.urls import path

from apps.pos.views import POSSaleListCreateView, POSSessionCloseView, POSSessionListOpenView

urlpatterns = [
    path("sessions/", POSSessionListOpenView.as_view(), name="pos-sessions"),
    path("sessions/<uuid:session_id>/close/", POSSessionCloseView.as_view(), name="pos-session-close"),
    path("sales/", POSSaleListCreateView.as_view(), name="pos-sales"),
]
