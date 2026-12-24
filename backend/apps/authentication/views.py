"""Authentication API views using HttpOnly cookies (no JWTs in JSON responses)."""
from django.conf import settings
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.serializers import UserSerializer
from apps.audit.services import log_event
from apps.authentication.cookies import clear_auth_cookies, set_auth_cookies
from apps.authentication.openapi import (
    CSRFResponseSerializer,
    EnvelopeMessageSerializer,
    SessionUserEnvelopeSerializer,
)
from apps.authentication.serializers import (
    GoogleAuthSerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    VerifyEmailSerializer,
)
from apps.authentication.services import (
    authenticate_with_email,
    authenticate_with_google,
    change_password,
    confirm_password_reset,
    issue_session_tokens,
    register_user,
    request_password_reset,
    revoke_session_by_token,
    verify_email_token,
)
from apps.authentication.throttles import (
    GoogleAuthRateThrottle,
    LoginRateThrottle,
    PasswordResetRateThrottle,
    RegisterRateThrottle,
)
from apps.authentication.tokens import TokenValidationError, decode_jwt
from apps.permissions.drf_permissions import IsActiveAuthenticated
from apps.permissions.services import get_effective_permissions
from apps.tenants.context import resolve_tenant_context
from apps.tenants.serializers import BusinessMembershipSerializer
from apps.tenants.services import get_user_memberships
from common.responses import success_response


def _build_session_payload(user, request) -> dict:
    """Return safe user profile, memberships, and effective permissions (never tokens)."""
    active_tenant = resolve_tenant_context(request, required=False)
    memberships = get_user_memberships(user, active_only=True)
    return {
        "user": UserSerializer(user, context={"request": request}).data,
        "memberships": BusinessMembershipSerializer(memberships, many=True).data,
        "platform_permissions": sorted(get_effective_permissions(user, tenant_id=None)),
        "active_tenant_id": str(active_tenant.id) if active_tenant else None,
        "tenant_permissions": (
            sorted(get_effective_permissions(user, tenant_id=active_tenant.id))
            if active_tenant is not None
            else []
        ),
    }


def _resolve_actor_best_effort(request) -> User | None:
    """Decode access cookie solely for audit attribution during logout (never rotates)."""
    raw_access = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS_NAME)
    if not raw_access:
        return None
    try:
        payload = decode_jwt(raw_access, expected_type="access")
        return User.objects.filter(id=payload["sub"]).first()
    except TokenValidationError:
        return None


class PublicAuthAPIView(APIView):
    """
    Base class for unauthenticated auth endpoints.

    Disables CookieJWTAuthentication so stale cookies never block login/register/verify
    or trigger unnecessary rotation during logout, while preserving HTTP 401 semantics
    for AuthenticationFailed responses.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def get_authenticate_header(self, request) -> str:
        return 'Cookie realm="api"'


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CSRFTokenView(PublicAuthAPIView):
    """Issue a CSRF cookie so SPA clients can attach X-CSRFToken on unsafe requests."""

    @extend_schema(
        tags=["Authentication"],
        summary="Obtain CSRF cookie and token",
        responses={200: CSRFResponseSerializer},
    )
    def get(self, request):
        token = get_token(request)
        return success_response(
            data={"csrf_token": token},
            message="CSRF cookie set.",
        )


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(PublicAuthAPIView):
    throttle_classes = [RegisterRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Register a new user account",
        request=RegisterSerializer,
        responses={
            201: SessionUserEnvelopeSerializer,
            400: OpenApiResponse(description="Validation error."),
        },
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user, _raw_token = register_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            phone_number=data.get("phone_number", ""),
            request=request,
        )
        access, refresh, _session = issue_session_tokens(user, request=request)
        request.user = user
        response = success_response(
            data=_build_session_payload(user, request),
            message="Account created successfully. Please verify your email address.",
            status_code=status.HTTP_201_CREATED,
        )
        set_auth_cookies(response, access_token=access, refresh_token=refresh)
        return response


@method_decorator(csrf_protect, name="dispatch")
class LoginView(PublicAuthAPIView):
    throttle_classes = [LoginRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Sign in with email and password",
        request=LoginSerializer,
        responses={
            200: SessionUserEnvelopeSerializer,
            401: OpenApiResponse(description="Invalid credentials or suspended account."),
            429: OpenApiResponse(description="Rate limit exceeded."),
        },
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_with_email(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            request=request,
        )
        access, refresh, _session = issue_session_tokens(user, request=request)
        request.user = user
        response = success_response(
            data=_build_session_payload(user, request),
            message="Signed in successfully.",
        )
        set_auth_cookies(response, access_token=access, refresh_token=refresh)
        return response


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(PublicAuthAPIView):
    # Avoid automatic refresh rotation right before revoking the token family.

    @extend_schema(
        tags=["Authentication"],
        summary="Revoke refresh session and clear authentication cookies",
        request=None,
        responses={200: EnvelopeMessageSerializer},
    )
    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH_NAME)
        actor = _resolve_actor_best_effort(request)
        revoke_session_by_token(raw_refresh, reason="logout")
        if actor is not None:
            log_event(
                action="auth.logout",
                resource_type="user",
                resource_id=str(actor.id),
                actor=actor,
                outcome="success",
                request=request,
            )
        django_request = getattr(request, "_request", request)
        django_request._pending_auth_cookies = None
        django_request._clear_auth_cookies = True
        response = success_response(data={}, message="Signed out successfully.")
        clear_auth_cookies(response)
        return response


class CurrentUserView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Get current authenticated user, memberships, and effective permissions",
        responses={
            200: SessionUserEnvelopeSerializer,
            401: OpenApiResponse(description="Authentication required."),
        },
    )
    def get(self, request):
        return success_response(
            data=_build_session_payload(request.user, request),
            message="Authenticated session retrieved.",
        )


class PasswordChangeView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Change password for the authenticated user",
        request=PasswordChangeSerializer,
        responses={200: EnvelopeMessageSerializer},
    )
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        change_password(
            user=request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
            current_refresh_token=request.COOKIES.get(settings.AUTH_COOKIE_REFRESH_NAME),
            request=request,
        )
        return success_response(data={}, message="Password updated successfully.")


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetRequestView(PublicAuthAPIView):
    throttle_classes = [PasswordResetRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Request a password reset email",
        request=PasswordResetRequestSerializer,
        responses={200: EnvelopeMessageSerializer},
    )
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(email=serializer.validated_data["email"], request=request)
        return success_response(
            data={},
            message="If an account exists for that email, a password reset link has been sent.",
        )


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetConfirmView(PublicAuthAPIView):
    throttle_classes = [PasswordResetRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Confirm a password reset using a one-time token",
        request=PasswordResetConfirmSerializer,
        responses={
            200: EnvelopeMessageSerializer,
            400: OpenApiResponse(description="Invalid or expired token."),
        },
    )
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_password_reset(
            raw_token=serializer.validated_data["token"],
            new_password=serializer.validated_data["new_password"],
            request=request,
        )
        return success_response(data={}, message="Password has been reset successfully.")


@method_decorator(csrf_protect, name="dispatch")
class VerifyEmailView(PublicAuthAPIView):

    @extend_schema(
        tags=["Authentication"],
        summary="Verify a user's email address with a one-time token",
        request=VerifyEmailSerializer,
        responses={
            200: UserSerializer,
            400: OpenApiResponse(description="Invalid or expired token."),
        },
    )
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = verify_email_token(raw_token=serializer.validated_data["token"], request=request)
        return success_response(
            data={"user": UserSerializer(user, context={"request": request}).data},
            message="Email address verified successfully.",
        )


@method_decorator(csrf_protect, name="dispatch")
class GoogleAuthView(PublicAuthAPIView):
    throttle_classes = [GoogleAuthRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        summary="Sign in using a Google OpenID Connect ID token",
        request=GoogleAuthSerializer,
        responses={
            200: SessionUserEnvelopeSerializer,
            401: OpenApiResponse(description="Google ID token validation failed."),
        },
    )
    def post(self, request):
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_with_google(
            raw_id_token=serializer.validated_data["id_token"],
            request=request,
        )
        access, refresh, _session = issue_session_tokens(user, request=request)
        request.user = user
        response = success_response(
            data=_build_session_payload(user, request),
            message="Signed in with Google successfully.",
        )
        set_auth_cookies(response, access_token=access, refresh_token=refresh)
        return response
