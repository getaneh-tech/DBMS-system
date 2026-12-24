from django.contrib import admin

from apps.permissions.models import (
    DirectUserPermission,
    Permission,
    Role,
    RolePermission,
    UserRoleAssignment,
)


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "scope"]
    list_filter = ["scope"]
    search_fields = ["code", "name"]


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "scope", "is_system"]
    list_filter = ["scope", "is_system"]
    search_fields = ["name", "slug"]


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ["role", "permission", "created_at"]


@admin.register(UserRoleAssignment)
class UserRoleAssignmentAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "tenant", "is_active", "created_at"]
    list_filter = ["is_active", "role"]
    search_fields = ["user__email", "role__slug"]


@admin.register(DirectUserPermission)
class DirectUserPermissionAdmin(admin.ModelAdmin):
    list_display = ["user", "permission", "tenant", "effect", "created_at"]
    list_filter = ["effect"]
    search_fields = ["user__email", "permission__code"]
