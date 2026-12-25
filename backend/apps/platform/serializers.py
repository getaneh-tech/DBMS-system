from decimal import Decimal

from rest_framework import serializers

from apps.platform.models import (
    BusinessSubscription,
    CommissionRecord,
    CommissionRule,
    DisputeStatus,
    PlatformDispute,
    PlatformSetting,
    SubscriptionPlan,
    SubscriptionStatus,
)


class PlatformSettingSerializer(serializers.ModelSerializer):
    updated_by_email = serializers.EmailField(
        source="updated_by.email", read_only=True, default=None
    )

    class Meta:
        model = PlatformSetting
        fields = [
            "id",
            "platform_name",
            "support_email",
            "default_currency",
            "default_country",
            "default_tax_rate_percent",
            "allow_customer_registrations",
            "allow_business_registrations",
            "maintenance_mode",
            "updated_by_email",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_by_email", "updated_at"]


class PlatformDisputeSerializer(serializers.ModelSerializer):
    opened_by_email = serializers.EmailField(source="opened_by.email", read_only=True)
    resolved_by_email = serializers.EmailField(
        source="resolved_by.email", read_only=True, default=None
    )
    tenant_name = serializers.CharField(source="tenant.name", read_only=True, default=None)
    seller_order_number = serializers.CharField(
        source="seller_order.order_number", read_only=True, default=None
    )

    class Meta:
        model = PlatformDispute
        fields = [
            "id",
            "reference_number",
            "opened_by",
            "opened_by_email",
            "tenant",
            "tenant_name",
            "seller_order",
            "seller_order_number",
            "subject",
            "description",
            "status",
            "resolution_notes",
            "resolved_by_email",
            "resolved_at",
            "created_at",
            "updated_at",
        ]


class PlatformDisputeCreateSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField(required=False, allow_null=True)
    seller_order_id = serializers.UUIDField(required=False, allow_null=True)
    subject = serializers.CharField(max_length=180)
    description = serializers.CharField(max_length=2000)


class PlatformDisputeResolveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[DisputeStatus.UNDER_REVIEW, DisputeStatus.RESOLVED, DisputeStatus.DISMISSED]
    )
    resolution_notes = serializers.CharField(
        max_length=2000, required=False, allow_blank=True, default=""
    )


class CommissionRuleSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)

    class Meta:
        model = CommissionRule
        fields = [
            "id",
            "name",
            "category",
            "category_name",
            "rate_percent",
            "is_active",
            "effective_from",
            "created_at",
        ]
        read_only_fields = ["id", "effective_from", "created_at"]


class CommissionRuleCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    category_id = serializers.UUIDField(required=False, allow_null=True)
    rate_percent = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0.00"), max_value=Decimal("100.00")
    )
    is_active = serializers.BooleanField(default=True)


class CommissionRecordSerializer(serializers.ModelSerializer):
    seller_order_number = serializers.CharField(
        source="seller_order.order_number", read_only=True
    )
    tenant_name = serializers.CharField(source="tenant.name", read_only=True)

    class Meta:
        model = CommissionRecord
        fields = [
            "id",
            "seller_order",
            "seller_order_number",
            "tenant",
            "tenant_name",
            "commission_rule",
            "applied_rate_percent",
            "gross_amount",
            "commission_amount",
            "seller_net_amount",
            "currency",
            "status",
            "reversed_reason",
            "settled_at",
            "created_at",
        ]


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            "id",
            "name",
            "code",
            "description",
            "monthly_price",
            "currency",
            "trial_days",
            "max_products",
            "max_branches",
            "max_employees",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class BusinessSubscriptionSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source="tenant.name", read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True)
    plan_code = serializers.CharField(source="plan.code", read_only=True)
    monthly_price = serializers.DecimalField(
        source="plan.monthly_price", max_digits=12, decimal_places=2, read_only=True
    )
    max_products = serializers.IntegerField(source="plan.max_products", read_only=True)
    max_branches = serializers.IntegerField(source="plan.max_branches", read_only=True)
    max_employees = serializers.IntegerField(source="plan.max_employees", read_only=True)

    class Meta:
        model = BusinessSubscription
        fields = [
            "id",
            "tenant",
            "tenant_name",
            "plan",
            "plan_name",
            "plan_code",
            "monthly_price",
            "max_products",
            "max_branches",
            "max_employees",
            "status",
            "started_at",
            "trial_ends_at",
            "current_period_end",
            "cancelled_at",
            "updated_at",
        ]


class BusinessSubscriptionAssignSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField()
    plan_id = serializers.UUIDField()
    status = serializers.ChoiceField(
        choices=SubscriptionStatus.choices, default=SubscriptionStatus.ACTIVE
    )
