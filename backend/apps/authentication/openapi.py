"""OpenAPI schema extensions and shared response serializers for DBMS API."""
from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework import serializers


class CookieJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Documents HttpOnly cookie-based JWT authentication in the OpenAPI schema."""

    target_class = "apps.authentication.backends.CookieJWTAuthentication"
    name = "cookieJWTAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": settings.AUTH_COOKIE_ACCESS_NAME,
            "description": (
                f"HttpOnly JWT access cookie (`{settings.AUTH_COOKIE_ACCESS_NAME}`, 15 min TTL). "
                f"Automatically renewed server-side using the HttpOnly refresh cookie "
                f"(`{settings.AUTH_COOKIE_REFRESH_NAME}`, 30 day TTL) with atomic rotation and "
                "reuse detection. Unsafe methods also require the `X-CSRFToken` header matching "
                "the `csrftoken` cookie from `GET /api/v1/auth/csrf/`."
            ),
        }


class EnvelopeMessageSerializer(serializers.Serializer):
    """Standard DBMS JSON response envelope."""

    success = serializers.BooleanField()
    message = serializers.CharField()
    data = serializers.DictField()


class CSRFResponseSerializer(serializers.Serializer):
    csrf_token = serializers.CharField()


class SessionUserEnvelopeSerializer(serializers.Serializer):
    user = serializers.DictField()
    memberships = serializers.ListField(child=serializers.DictField())
    platform_permissions = serializers.ListField(child=serializers.CharField())
    active_tenant_id = serializers.CharField(allow_null=True)
    tenant_permissions = serializers.ListField(child=serializers.CharField())


class EffectivePermissionsSerializer(serializers.Serializer):
    platform_permissions = serializers.ListField(child=serializers.CharField())
    active_tenant_id = serializers.CharField(allow_null=True)
    tenant_permissions = serializers.ListField(child=serializers.CharField())
