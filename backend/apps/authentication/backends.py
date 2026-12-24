"""DRF authentication backend reading HttpOnly JWT cookies with CSRF enforcement."""
from django.conf import settings
from rest_framework import HTTP_HEADER_ENCODING
from rest_framework.authentication import BaseAuthentication, CSRFCheck
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied

from apps.accounts.models import User
from apps.authentication.services import rotate_refresh_token
from apps.authentication.tokens import TokenExpiredError, TokenValidationError, decode_jwt


def _get_client_request(request):
    return getattr(request, "_request", request)


def enforce_csrf(request) -> None:
    """Validate Django CSRF token on unsafe HTTP methods authenticated via cookies."""
    check = CSRFCheck(lambda req: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise PermissionDenied(f"CSRF verification failed: {reason}")


class CookieJWTAuthentication(BaseAuthentication):
    """
    Authenticate requests using HttpOnly `dbms_access` / `dbms_refresh` cookies.

    If the access token is expired and a valid refresh cookie is present, rotates
    the refresh session atomically (with concurrency grace window) and queues new
    HttpOnly cookies on the underlying Django request for `AuthCookieMiddleware`.
    """

    def authenticate(self, request):
        raw_access = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS_NAME)
        raw_refresh = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH_NAME)

        if not raw_access and not raw_refresh:
            return None

        django_request = _get_client_request(request)

        if raw_access:
            try:
                payload = decode_jwt(raw_access, expected_type="access")
                user = User.objects.filter(id=payload["sub"]).first()
                if user is None or not user.can_authenticate():
                    django_request._clear_auth_cookies = True
                    raise AuthenticationFailed("Account is inactive or suspended.")
                self._check_csrf_if_unsafe(request)
                return (user, payload)
            except TokenExpiredError:
                pass
            except TokenValidationError as exc:
                django_request._clear_auth_cookies = True
                raise AuthenticationFailed("Invalid access token.") from exc

        if not raw_refresh:
            raise AuthenticationFailed("Access token expired. Please sign in again.")

        # Centralized automatic access-token renewal
        self._check_csrf_if_unsafe(request)
        try:
            new_access, new_refresh, user = rotate_refresh_token(raw_refresh, request=request)
        except AuthenticationFailed:
            django_request._clear_auth_cookies = True
            raise

        django_request._pending_auth_cookies = (new_access, new_refresh)
        return (user, {"renewed": True})

    def _check_csrf_if_unsafe(self, request) -> None:
        if request.method not in ("GET", "HEAD", "OPTIONS", "TRACE"):
            enforce_csrf(_get_client_request(request))

    def authenticate_header(self, request) -> str:
        return f'Cookie realm="api" ({HTTP_HEADER_ENCODING})'
