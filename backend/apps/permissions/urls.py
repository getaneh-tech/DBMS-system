from django.urls import path

from apps.permissions.views import (
    DirectPermissionAssignView,
    MyEffectivePermissionsView,
    PermissionListView,
    RoleAssignView,
    RoleListCreateView,
)

app_name = "permissions"

urlpatterns = [
    path("", PermissionListView.as_view(), name="permission-list"),
    path("me/", MyEffectivePermissionsView.as_view(), name="my-permissions"),
    path("roles/", RoleListCreateView.as_view(), name="role-list-create"),
    path("assignments/roles/", RoleAssignView.as_view(), name="role-assign"),
    path("assignments/direct/", DirectPermissionAssignView.as_view(), name="direct-assign"),
]
