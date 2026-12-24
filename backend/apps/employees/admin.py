from django.contrib import admin

from apps.employees.models import BusinessInvitation, EmployeeProfile


@admin.register(BusinessInvitation)
class BusinessInvitationAdmin(admin.ModelAdmin):
    list_display = ["email", "tenant", "role", "branch", "status", "expires_at"]
    list_filter = ["status", "tenant"]
    search_fields = ["email", "tenant__name"]


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ["membership", "job_title", "employee_code", "primary_branch", "hired_at"]
    list_filter = ["tenant"]
    search_fields = ["membership__user__email", "employee_code", "job_title"]
