import csv
import io

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from apps.businesses.models import BusinessCategory
from apps.orders.models import SellerOrder
from apps.permissions.drf_permissions import (
    IsActiveAuthenticated,
    IsTenantMember,
    require_permission,
)
from apps.platform.models import (
    BusinessSubscription,
    CommissionRecord,
    CommissionRule,
    PlatformDispute,
    SubscriptionPlan,
)
from apps.platform.serializers import (
    BusinessSubscriptionAssignSerializer,
    BusinessSubscriptionSerializer,
    CommissionRecordSerializer,
    CommissionRuleCreateSerializer,
    CommissionRuleSerializer,
    PlatformDisputeCreateSerializer,
    PlatformDisputeResolveSerializer,
    PlatformDisputeSerializer,
    PlatformSettingSerializer,
    SubscriptionPlanSerializer,
)
from apps.platform.services import (
    assign_business_subscription,
    build_platform_analytics,
    create_commission_rule,
    get_or_create_platform_settings,
    open_dispute,
    resolve_dispute,
    settle_commission_record,
    update_platform_settings,
)
from apps.tenants.context import resolve_tenant_context
from apps.tenants.models import Tenant
from common.responses import success_response


def _parse_analytics_dates(request):
    start_raw = request.query_params.get("start_date")
    end_raw = request.query_params.get("end_date")
    start_date = parse_date(start_raw) if start_raw else None
    end_date = parse_date(end_raw) if end_raw else None
    if start_raw and start_date is None:
        raise ValidationError({"start_date": "Invalid date format (YYYY-MM-DD)."})
    if end_raw and end_date is None:
        raise ValidationError({"end_date": "Invalid date format (YYYY-MM-DD)."})
    return start_date, end_date


class PlatformAnalyticsView(APIView):
    permission_classes = [require_permission("platform.analytics.view")]

    @extend_schema(tags=["Platform"], responses={200: dict})
    def get(self, request):
        start_date, end_date = _parse_analytics_dates(request)
        return success_response(
            build_platform_analytics(start_date=start_date, end_date=end_date),
            "Platform analytics retrieved.",
        )


class PlatformAnalyticsExportView(APIView):
    permission_classes = [require_permission("platform.analytics.view")]

    @extend_schema(tags=["Platform"], responses={200: str})
    def get(self, request):
        start_date, end_date = _parse_analytics_dates(request)
        analytics = build_platform_analytics(start_date=start_date, end_date=end_date)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Section", "Metric", "Value"])
        for section in ("users", "businesses", "marketplace", "subscriptions", "governance"):
            for key, val in analytics[section].items():
                writer.writerow([section, key, val])

        response = HttpResponse(buf.getvalue(), content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="platform-analytics.csv"'
        return response


class PlatformSettingView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("platform.dashboard.view")()]
        return [require_permission("platform.settings.manage")()]

    @extend_schema(tags=["Platform"], responses={200: PlatformSettingSerializer})
    def get(self, request):
        setting = get_or_create_platform_settings()
        return success_response(
            PlatformSettingSerializer(setting).data,
            "Platform settings retrieved.",
        )

    @extend_schema(
        tags=["Platform"],
        request=PlatformSettingSerializer,
        responses={200: PlatformSettingSerializer},
    )
    def patch(self, request):
        serializer = PlatformSettingSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_platform_settings(data=serializer.validated_data, actor=request.user)
        return success_response(
            PlatformSettingSerializer(updated).data,
            "Platform settings updated.",
        )


class PlatformDisputeListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("platform.disputes.view")()]
        return [require_permission("platform.disputes.manage")()]

    @extend_schema(tags=["Platform"], responses={200: PlatformDisputeSerializer(many=True)})
    def get(self, request):
        qs = PlatformDispute.objects.select_related(
            "opened_by", "resolved_by", "tenant", "seller_order"
        ).order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return success_response(
            PlatformDisputeSerializer(qs[:100], many=True).data,
            "Platform disputes retrieved.",
        )

    @extend_schema(
        tags=["Platform"],
        request=PlatformDisputeCreateSerializer,
        responses={201: PlatformDisputeSerializer},
    )
    def post(self, request):
        serializer = PlatformDisputeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        tenant = (
            get_object_or_404(Tenant, id=data["tenant_id"])
            if data.get("tenant_id")
            else None
        )
        seller_order = (
            get_object_or_404(SellerOrder, id=data["seller_order_id"])
            if data.get("seller_order_id")
            else None
        )
        dispute = open_dispute(
            opened_by=request.user,
            subject=data["subject"],
            description=data["description"],
            tenant=tenant,
            seller_order=seller_order,
        )
        return success_response(
            PlatformDisputeSerializer(dispute).data,
            "Dispute opened.",
            status_code=status.HTTP_201_CREATED,
        )


class PlatformDisputeResolveView(APIView):
    permission_classes = [require_permission("platform.disputes.manage")]

    @extend_schema(
        tags=["Platform"],
        request=PlatformDisputeResolveSerializer,
        responses={200: PlatformDisputeSerializer},
    )
    def post(self, request, dispute_id):
        dispute = get_object_or_404(PlatformDispute, id=dispute_id)
        serializer = PlatformDisputeResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = resolve_dispute(
            dispute=dispute,
            new_status=serializer.validated_data["status"],
            resolution_notes=serializer.validated_data.get("resolution_notes", ""),
            actor=request.user,
        )
        return success_response(
            PlatformDisputeSerializer(updated).data,
            "Dispute status updated.",
        )


class CommissionRuleListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [require_permission("platform.commissions.view")()]
        return [require_permission("platform.commissions.manage")()]

    @extend_schema(tags=["Platform"], responses={200: CommissionRuleSerializer(many=True)})
    def get(self, request):
        qs = CommissionRule.objects.select_related("category").order_by("-is_active", "-created_at")
        return success_response(
            CommissionRuleSerializer(qs, many=True).data,
            "Commission rules retrieved.",
        )

    @extend_schema(
        tags=["Platform"],
        request=CommissionRuleCreateSerializer,
        responses={201: CommissionRuleSerializer},
    )
    def post(self, request):
        serializer = CommissionRuleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        category = (
            get_object_or_404(BusinessCategory, id=data["category_id"])
            if data.get("category_id")
            else None
        )
        rule = create_commission_rule(
            name=data["name"],
            category=category,
            rate_percent=data["rate_percent"],
            is_active=data["is_active"],
            actor=request.user,
        )
        return success_response(
            CommissionRuleSerializer(rule).data,
            "Commission rule created.",
            status_code=status.HTTP_201_CREATED,
        )


class CommissionRecordListView(APIView):
    permission_classes = [require_permission("platform.commissions.view")]

    @extend_schema(tags=["Platform"], responses={200: CommissionRecordSerializer(many=True)})
    def get(self, request):
        qs = CommissionRecord.objects.select_related("seller_order", "tenant").order_by(
            "-created_at"
        )
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return success_response(
            CommissionRecordSerializer(qs[:100], many=True).data,
            "Commission records retrieved.",
        )


class CommissionRecordSettleView(APIView):
    permission_classes = [require_permission("platform.commissions.manage")]

    @extend_schema(tags=["Platform"], request=None, responses={200: CommissionRecordSerializer})
    def post(self, request, record_id):
        record = get_object_or_404(CommissionRecord, id=record_id)
        updated = settle_commission_record(record=record, actor=request.user)
        return success_response(
            CommissionRecordSerializer(updated).data,
            "Commission settled.",
        )


class SubscriptionPlanListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated()]
        return [require_permission("platform.subscriptions.manage")()]

    @extend_schema(tags=["Platform"], responses={200: SubscriptionPlanSerializer(many=True)})
    def get(self, request):
        qs = SubscriptionPlan.objects.all().order_by("monthly_price", "name")
        return success_response(
            SubscriptionPlanSerializer(qs, many=True).data,
            "Subscription plans retrieved.",
        )

    @extend_schema(
        tags=["Platform"],
        request=SubscriptionPlanSerializer,
        responses={201: SubscriptionPlanSerializer},
    )
    def post(self, request):
        serializer = SubscriptionPlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = serializer.save()
        return success_response(
            SubscriptionPlanSerializer(plan).data,
            "Subscription plan created.",
            status_code=status.HTTP_201_CREATED,
        )


class SubscriptionPlanDetailView(APIView):
    permission_classes = [require_permission("platform.subscriptions.manage")]

    @extend_schema(
        tags=["Platform"],
        request=SubscriptionPlanSerializer,
        responses={200: SubscriptionPlanSerializer},
    )
    def patch(self, request, plan_id):
        plan = get_object_or_404(SubscriptionPlan, id=plan_id)
        serializer = SubscriptionPlanSerializer(plan, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(SubscriptionPlanSerializer(plan).data, "Subscription plan updated.")


class BusinessSubscriptionListView(APIView):
    permission_classes = [require_permission("platform.subscriptions.view")]

    @extend_schema(tags=["Platform"], responses={200: BusinessSubscriptionSerializer(many=True)})
    def get(self, request):
        qs = BusinessSubscription.objects.select_related("tenant", "plan").order_by("-updated_at")
        return success_response(
            BusinessSubscriptionSerializer(qs[:100], many=True).data,
            "Business subscriptions retrieved.",
        )


class BusinessSubscriptionAssignView(APIView):
    permission_classes = [require_permission("platform.subscriptions.manage")]

    @extend_schema(
        tags=["Platform"],
        request=BusinessSubscriptionAssignSerializer,
        responses={200: BusinessSubscriptionSerializer},
    )
    def post(self, request):
        serializer = BusinessSubscriptionAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        tenant = get_object_or_404(Tenant, id=data["tenant_id"])
        plan = get_object_or_404(SubscriptionPlan, id=data["plan_id"])
        sub = assign_business_subscription(
            tenant=tenant,
            plan=plan,
            status=data["status"],
            actor=request.user,
        )
        return success_response(
            BusinessSubscriptionSerializer(sub).data,
            "Business subscription updated.",
        )


class MyTenantSubscriptionView(APIView):
    permission_classes = [IsActiveAuthenticated, IsTenantMember]

    @extend_schema(tags=["Platform"], responses={200: BusinessSubscriptionSerializer})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        sub = BusinessSubscription.objects.select_related("tenant", "plan").filter(
            tenant=tenant
        ).first()
        if sub is None:
            return success_response(None, "No active subscription assigned.")
        return success_response(
            BusinessSubscriptionSerializer(sub).data,
            "Tenant subscription retrieved.",
        )
