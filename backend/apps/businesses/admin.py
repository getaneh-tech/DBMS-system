from django.contrib import admin

from apps.businesses.models import (
    Branch,
    BusinessCategory,
    BusinessProfile,
    BusinessVerificationDocument,
    BusinessVerificationHistory,
)


@admin.register(BusinessCategory)
class BusinessCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name", "slug"]


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ["display_name", "owner", "category", "verification_status", "city", "created_at"]
    list_filter = ["verification_status", "category"]
    search_fields = ["display_name", "legal_name", "registration_number", "tax_id"]


@admin.register(BusinessVerificationDocument)
class BusinessVerificationDocumentAdmin(admin.ModelAdmin):
    list_display = ["business", "document_type", "original_filename", "status", "created_at"]
    list_filter = ["document_type", "status"]


@admin.register(BusinessVerificationHistory)
class BusinessVerificationHistoryAdmin(admin.ModelAdmin):
    list_display = ["business", "from_status", "to_status", "actor_email", "created_at"]
    readonly_fields = [f.name for f in BusinessVerificationHistory._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "tenant", "city", "is_primary", "is_active"]
    list_filter = ["is_primary", "is_active"]
    search_fields = ["name", "code", "city"]
