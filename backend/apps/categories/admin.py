from django.contrib import admin

from apps.categories.models import ProductCategory


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "parent", "sort_order", "is_active", "is_visible"]
    list_filter = ["is_active", "is_visible"]
    search_fields = ["name", "slug"]
