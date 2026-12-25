from rest_framework import serializers

from apps.engagement.models import (
    Complaint,
    ComplaintCategory,
    ComplaintStatus,
    Favorite,
    ProductReview,
)


class FavoriteSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    effective_price = serializers.DecimalField(
        source="product.effective_price", max_digits=12, decimal_places=2, read_only=True
    )
    currency = serializers.CharField(source="product.currency", read_only=True)
    is_available = serializers.BooleanField(
        source="product.is_available_for_purchase", read_only=True
    )
    business_name = serializers.CharField(source="product.business.display_name", read_only=True)

    class Meta:
        model = Favorite
        fields = [
            "id",
            "product",
            "product_name",
            "product_slug",
            "effective_price",
            "currency",
            "is_available",
            "business_name",
            "created_at",
        ]


class FavoriteCreateSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()


class ProductReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = [
            "id",
            "product",
            "reviewer_name",
            "rating",
            "title",
            "comment",
            "is_verified_purchase",
            "is_moderated_hidden",
            "created_at",
        ]

    def get_reviewer_name(self, obj: ProductReview) -> str:
        name = f"{obj.user.first_name} {obj.user.last_name}".strip()
        return name or obj.user.email.split("@")[0]


class ProductReviewCreateSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    title = serializers.CharField(max_length=140, required=False, allow_blank=True, default="")
    comment = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")


class ReviewModerateSerializer(serializers.Serializer):
    hide = serializers.BooleanField()
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class ComplaintSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    tenant_name = serializers.CharField(source="tenant.name", read_only=True, default=None)
    seller_order_number = serializers.CharField(
        source="seller_order.order_number", read_only=True, default=None
    )

    class Meta:
        model = Complaint
        fields = [
            "id",
            "reference_number",
            "customer_email",
            "tenant",
            "tenant_name",
            "seller_order",
            "seller_order_number",
            "category",
            "subject",
            "description",
            "status",
            "seller_response",
            "resolution_notes",
            "resolved_at",
            "created_at",
            "updated_at",
        ]


class ComplaintCreateSerializer(serializers.Serializer):
    seller_order_id = serializers.UUIDField(required=False, allow_null=True)
    category = serializers.ChoiceField(
        choices=ComplaintCategory.choices, default=ComplaintCategory.OTHER
    )
    subject = serializers.CharField(max_length=180)
    description = serializers.CharField(max_length=2000)


class ComplaintSellerResponseSerializer(serializers.Serializer):
    seller_response = serializers.CharField(max_length=2000)


class ComplaintResolveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            ComplaintStatus.UNDER_REVIEW,
            ComplaintStatus.RESOLVED,
            ComplaintStatus.CLOSED,
        ]
    )
    resolution_notes = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
