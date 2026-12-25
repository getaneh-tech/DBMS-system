"""Root URL configuration for the DBMS API."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)


def health_check(_request):
    """Lightweight liveness/readiness endpoint verifying database connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse(
            {
                "success": True,
                "message": "Service is healthy.",
                "data": {"status": "ok", "database": "connected"},
            }
        )
    except Exception:
        return JsonResponse(
            {
                "success": False,
                "message": "Database connectivity check failed.",
                "errors": {"database": ["unavailable"]},
            },
            status=503,
        )


urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/health/", health_check, name="health-check"),
    path("api/v1/auth/", include("apps.authentication.urls")),
    path("api/v1/users/", include("apps.accounts.urls")),
    path("api/v1/tenants/", include("apps.tenants.urls")),
    path("api/v1/businesses/", include("apps.businesses.urls")),
    path("api/v1/employees/", include("apps.employees.urls")),
    path("api/v1/categories/", include("apps.categories.urls")),
    path("api/v1/products/", include("apps.products.urls")),
    path("api/v1/customers/", include("apps.customers.urls")),
    path("api/v1/cart/", include("apps.cart.urls")),
    path("api/v1/inventory/", include("apps.inventory.urls")),
    path("api/v1/orders/", include("apps.orders.urls")),
    path("api/v1/payments/", include("apps.payments.urls")),
    path("api/v1/deliveries/", include("apps.deliveries.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/suppliers/", include("apps.suppliers.urls")),
    path("api/v1/expenses/", include("apps.expenses.urls")),
    path("api/v1/pos/", include("apps.pos.urls")),
    path("api/v1/reports/", include("apps.reports.urls")),
    path("api/v1/platform/", include("apps.platform.urls")),
    path("api/v1/engagement/", include("apps.engagement.urls")),
    path("api/v1/returns/", include("apps.returns.urls")),
    path("api/v1/permissions/", include("apps.permissions.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    # OpenAPI schema & docs
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
