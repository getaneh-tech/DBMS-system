from rest_framework import serializers

from apps.categories.models import ProductCategory


class ProductCategorySerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True, default="")
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductCategory
        fields = [
            "id",
            "name",
            "slug",
            "parent",
            "parent_name",
            "description",
            "image_url",
            "sort_order",
            "is_active",
            "is_visible",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def get_image_url(self, obj: ProductCategory) -> str | None:
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url


class ProductCategoryWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = [
            "name",
            "parent",
            "description",
            "image",
            "sort_order",
            "is_active",
            "is_visible",
        ]
