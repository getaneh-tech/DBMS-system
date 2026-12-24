"""Serializers for Phase 2 Business Management resources."""
from rest_framework import serializers

from apps.businesses.models import (
    Branch,
    BusinessCategory,
    BusinessProfile,
    BusinessVerificationDocument,
    BusinessVerificationHistory,
    DocumentStatus,
    DocumentType,
    VerificationStatus,
)


class BusinessCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessCategory
        fields = ["id", "name", "slug", "description", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]


class BusinessCategoryWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessCategory
        fields = ["name", "description", "is_active"]


class BusinessProfileSerializer(serializers.ModelSerializer):
    tenant_id = serializers.UUIDField(source="tenant.id", read_only=True)
    tenant_status = serializers.CharField(source="tenant.status", read_only=True)
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    logo_url = serializers.SerializerMethodField()
    is_marketplace_eligible = serializers.ReadOnlyField()

    class Meta:
        model = BusinessProfile
        fields = [
            "id",
            "tenant_id",
            "tenant_status",
            "owner",
            "owner_email",
            "category",
            "category_name",
            "legal_name",
            "display_name",
            "description",
            "business_type",
            "registration_number",
            "tax_id",
            "contact_email",
            "contact_phone",
            "website",
            "country_code",
            "region",
            "city",
            "address_line",
            "postal_code",
            "logo_url",
            "opening_hours",
            "return_policy",
            "verification_status",
            "is_marketplace_eligible",
            "submitted_at",
            "reviewed_at",
            "decision_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_logo_url(self, obj: BusinessProfile) -> str | None:
        if not obj.logo:
            return None
        request = self.context.get("request")
        url = obj.logo.url
        return request.build_absolute_uri(url) if request else url


class BusinessRegisterSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(queryset=BusinessCategory.objects.all())
    legal_name = serializers.CharField(max_length=200)
    display_name = serializers.CharField(max_length=180)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    business_type = serializers.CharField(max_length=80, required=False, allow_blank=True, default="sole_proprietorship")
    registration_number = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    tax_id = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")
    contact_email = serializers.EmailField(max_length=254)
    contact_phone = serializers.CharField(max_length=20)
    website = serializers.URLField(max_length=255, required=False, allow_blank=True, default="")
    region = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    address_line = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    postal_code = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    opening_hours = serializers.JSONField(required=False, default=dict)
    return_policy = serializers.CharField(required=False, allow_blank=True, default="")
    submit_now = serializers.BooleanField(required=False, default=False)


class BusinessProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessProfile
        fields = [
            "category",
            "legal_name",
            "display_name",
            "description",
            "business_type",
            "registration_number",
            "tax_id",
            "contact_email",
            "contact_phone",
            "website",
            "region",
            "city",
            "address_line",
            "postal_code",
            "logo",
            "opening_hours",
            "return_policy",
        ]


class BusinessSubmitSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="", max_length=1000)


class BusinessReviewActionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=VerificationStatus.choices)
    notes = serializers.CharField(required=False, allow_blank=True, default="", max_length=2000)


class BusinessDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.EmailField(source="uploaded_by.email", read_only=True, default="")

    class Meta:
        model = BusinessVerificationDocument
        fields = [
            "id",
            "tenant",
            "business",
            "document_type",
            "original_filename",
            "content_type",
            "file_size",
            "status",
            "review_notes",
            "uploaded_by_email",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class BusinessDocumentUploadSerializer(serializers.Serializer):
    document_type = serializers.ChoiceField(choices=DocumentType.choices)
    file = serializers.FileField()


class BusinessDocumentReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=DocumentStatus.choices)
    review_notes = serializers.CharField(required=False, allow_blank=True, default="", max_length=1000)


class BusinessVerificationHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessVerificationHistory
        fields = ["id", "from_status", "to_status", "actor_email", "notes", "created_at"]
        read_only_fields = fields


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = [
            "id",
            "tenant",
            "business",
            "name",
            "code",
            "phone_number",
            "email",
            "region",
            "city",
            "address_line",
            "opening_hours",
            "is_primary",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "business", "created_at", "updated_at"]


class BranchWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = [
            "name",
            "code",
            "phone_number",
            "email",
            "region",
            "city",
            "address_line",
            "opening_hours",
            "is_primary",
            "is_active",
        ]
