from django.urls import path

from apps.reports.views import BusinessFinancialReportView

urlpatterns = [
    path("business/financial/", BusinessFinancialReportView.as_view(), name="reports-business-financial"),
]
