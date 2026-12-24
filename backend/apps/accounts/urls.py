from django.urls import path

from apps.accounts.views import (
    CurrentUserProfileUpdateView,
    UserActivateView,
    UserDetailView,
    UserListView,
    UserSuspendView,
)

app_name = "accounts"

urlpatterns = [
    path("", UserListView.as_view(), name="user-list"),
    path("me/profile/", CurrentUserProfileUpdateView.as_view(), name="user-profile-update"),
    path("<uuid:pk>/", UserDetailView.as_view(), name="user-detail"),
    path("<uuid:pk>/suspend/", UserSuspendView.as_view(), name="user-suspend"),
    path("<uuid:pk>/activate/", UserActivateView.as_view(), name="user-activate"),
]
