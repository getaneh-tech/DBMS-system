"""HttpOnly cookie management helpers for JWT authentication."""
from django.conf import settings


def set_auth_cookies(response, access_token: str, refresh_token: str | None = None) -> None:
    """Set secure HttpOnly cookies for access (and optionally refresh) JWTs."""
    access_max_age = settings.JWT_ACCESS_TOKEN_LIFETIME_MINUTES * 60
    response.set_cookie(
        key=settings.AUTH_COOKIE_ACCESS_NAME,
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        domain=settings.AUTH_COOKIE_DOMAIN,
        path=settings.AUTH_COOKIE_PATH,
    )
    if refresh_token is not None:
        refresh_max_age = settings.JWT_REFRESH_TOKEN_LIFETIME_DAYS * 86400
        response.set_cookie(
            key=settings.AUTH_COOKIE_REFRESH_NAME,
            value=refresh_token,
            max_age=refresh_max_age,
            httponly=True,
            secure=settings.AUTH_COOKIE_SECURE,
            samesite=settings.AUTH_COOKIE_SAMESITE,
            domain=settings.AUTH_COOKIE_DOMAIN,
            path=settings.AUTH_COOKIE_PATH,
        )


def clear_auth_cookies(response) -> None:
    """Delete authentication cookies cleanly."""
    for name in (settings.AUTH_COOKIE_ACCESS_NAME, settings.AUTH_COOKIE_REFRESH_NAME):
        response.delete_cookie(
            key=name,
            domain=settings.AUTH_COOKIE_DOMAIN,
            path=settings.AUTH_COOKIE_PATH,
            samesite=settings.AUTH_COOKIE_SAMESITE,
        )
