from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-created_at"]
    list_display = ["email", "first_name", "last_name", "account_status", "is_email_verified", "is_active"]
    list_filter = ["account_status", "is_email_verified", "is_active", "is_staff"]
    search_fields = ["email", "first_name", "last_name", "phone_number"]
    readonly_fields = ["id", "date_joined", "last_login", "created_at", "updated_at"]
    fieldsets = (
        (None, {"fields": ("id", "email", "password")}),
        ("Profile", {"fields": ("first_name", "last_name", "phone_number", "profile_image")}),
        ("Status", {"fields": ("account_status", "is_email_verified", "is_active", "is_staff", "is_superuser")}),
        ("Groups", {"fields": ("groups", "user_permissions")}),
        ("Timestamps", {"fields": ("date_joined", "last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "password1", "password2", "account_status"),
            },
        ),
    )
