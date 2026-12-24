from django.contrib import admin

from apps.tenants.models import BusinessMembership, Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["name", "slug"]
    readonly_fields = ["id", "created_at", "updated_at"]


@admin.register(BusinessMembership)
class BusinessMembershipAdmin(admin.ModelAdmin):
    list_display = ["user", "tenant", "status", "created_at"]
    list_filter = ["status", "tenant"]
    search_fields = ["user__email", "tenant__name"]
    readonly_fields = ["id", "created_at", "updated_at"]
