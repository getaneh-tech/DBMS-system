from django.utils.dateparse import parse_date
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from apps.permissions.drf_permissions import require_permission
from apps.reports.services import build_business_financial_report
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class BusinessFinancialReportView(APIView):
    permission_classes = [require_permission("reports.view", tenant_scoped=True)]

    @extend_schema(tags=["Reports"], responses={200: dict})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        start_raw = request.query_params.get("start_date")
        end_raw = request.query_params.get("end_date")
        start_date = parse_date(start_raw) if start_raw else None
        end_date = parse_date(end_raw) if end_raw else None
        if start_raw and start_date is None:
            raise ValidationError({"start_date": "Invalid date format (YYYY-MM-DD)."})
        if end_raw and end_date is None:
            raise ValidationError({"end_date": "Invalid date format (YYYY-MM-DD)."})

        report = build_business_financial_report(
            tenant=tenant,
            start_date=start_date,
            end_date=end_date,
        )
        return success_response(report, "Financial report generated.")
