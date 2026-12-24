from django.contrib import admin

from apps.authentication.models import ActionToken, ExternalIdentity, RefreshSession


@admin.register(RefreshSession)
class RefreshSessionAdmin(admin.ModelAdmin):
    list_display = ["user", "family_id", "rotated_at", "revoked_at", "expires_at", "created_at"]
    list_filter = ["revoked_at"]
    search_fields = ["user__email", "family_id"]
    readonly_fields = [f.name for f in RefreshSession._meta.fields if f.name != "revocation_reason"]


@admin.register(ExternalIdentity)
class ExternalIdentityAdmin(admin.ModelAdmin):
    list_display = ["user", "provider", "email", "is_verified", "created_at"]
    list_filter = ["provider", "is_verified"]
    search_fields = ["user__email", "email"]


@admin.register(ActionToken)
class ActionTokenAdmin(admin.ModelAdmin):
    list_display = ["user", "purpose", "expires_at", "used_at", "created_at"]
    list_filter = ["purpose"]
    search_fields = ["user__email"]
