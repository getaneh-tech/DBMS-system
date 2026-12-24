"""Serializers for tenant product management and public marketplace discovery."""
from rest_framework import serializers

from apps.businesses.models import BusinessProfile
from apps.categories.models import ProductCategory
from apps.products.models import Product, ProductImage, ProductStatus


class ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["id", "image_url", "alt_text", "sort_order", "is_primary", "created_at"]
        read_only_fields = fields

    def get_image_url(self, obj: ProductImage) -> str | None:
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url


class ProductImageUploadSerializer(serializers.Serializer):
    image = serializers.ImageField()
    alt_text = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
    is_primary = serializers.BooleanField(required=False, default=False)


class TenantProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    business_name = serializers.CharField(source="business.display_name", read_only=True)
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    is_available_for_purchase = serializers.ReadOnlyField()
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "tenant",
            "business",
            "business_name",
            "category",
            "category_name",
            "name",
            "slug",
            "sku",
            "description",
            "price",
            "discounted_price",
            "effective_price",
            "currency",
            "stock_quantity",
            "is_tracked",
            "min_order_quantity",
            "max_order_quantity",
            "attributes",
            "status",
            "is_visible",
            "is_moderated_hidden",
            "moderation_notes",
            "is_available_for_purchase",
            "images",
            "published_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class TenantProductWriteSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(queryset=ProductCategory.objects.all())

    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "sku",
            "description",
            "price",
            "discounted_price",
            "currency",
            "stock_quantity",
            "is_tracked",
            "min_order_quantity",
            "max_order_quantity",
            "attributes",
            "status",
            "is_visible",
        ]


class PublicProductSerializer(serializers.ModelSerializer):
    """Public marketplace representation (never exposes private tenant/business records)."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    business_id = serializers.UUIDField(source="business.id", read_only=True)
    business_name = serializers.CharField(source="business.display_name", read_only=True)
    business_city = serializers.CharField(source="business.city", read_only=True)
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    in_stock = serializers.SerializerMethodField()
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "sku",
            "description",
            "category",
            "category_name",
            "category_slug",
            "business_id",
            "business_name",
            "business_city",
            "price",
            "discounted_price",
            "effective_price",
            "currency",
            "stock_quantity",
            "is_tracked",
            "in_stock",
            "min_order_quantity",
            "max_order_quantity",
            "attributes",
            "images",
            "published_at",
        ]
        read_only_fields = fields

    def get_in_stock(self, obj: Product) -> bool:
        return (not obj.is_tracked) or obj.stock_quantity > 0


class PublicBusinessStorefrontSerializer(serializers.ModelSerializer):
    """Public storefront summary exposing only public seller metadata."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = BusinessProfile
        fields = [
            "id",
            "display_name",
            "category_name",
            "description",
            "city",
            "region",
            "website",
            "logo_url",
            "opening_hours",
            "return_policy",
        ]
        read_only_fields = fields

    def get_logo_url(self, obj: BusinessProfile) -> str | None:
        if not obj.logo:
            return None
        request = self.context.get("request")
        url = obj.logo.url
        return request.build_absolute_uri(url) if request else url


class ProductPublishSerializer(serializers.Serializer):
    publish = serializers.BooleanField(default=True)


class ProductModerateSerializer(serializers.Serializer):
    hide = serializers.BooleanField()
    notes = serializers.CharField(required=False, allow_blank=True, default="", max_length=1000)


class ProductStatusChoiceSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ProductStatus.choices)
