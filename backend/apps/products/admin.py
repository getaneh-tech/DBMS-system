from django.contrib import admin

from apps.products.models import Product, ProductImage


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "business", "category", "price", "stock_quantity", "status", "is_visible"]
    list_filter = ["status", "is_visible", "is_moderated_hidden", "category"]
    search_fields = ["name", "sku", "business__display_name"]


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ["product", "is_primary", "sort_order", "created_at"]
