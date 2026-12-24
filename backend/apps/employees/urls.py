from django.urls import path

from apps.employees.views import (
    EmployeeDetailView,
    EmployeeListView,
    EmployeeStatusView,
    InvitationAcceptView,
    InvitationListCreateView,
    InvitationRevokeView,
    TenantAssignableRolesView,
)

app_name = "employees"

urlpatterns = [
    path("", EmployeeListView.as_view(), name="employee-list"),
    path("roles/", TenantAssignableRolesView.as_view(), name="tenant-roles"),
    path("invitations/", InvitationListCreateView.as_view(), name="invitation-list-create"),
    path("invitations/accept/", InvitationAcceptView.as_view(), name="invitation-accept"),
    path("invitations/<uuid:pk>/revoke/", InvitationRevokeView.as_view(), name="invitation-revoke"),
    path("<uuid:pk>/", EmployeeDetailView.as_view(), name="employee-detail"),
    path("<uuid:pk>/status/", EmployeeStatusView.as_view(), name="employee-status"),
]
