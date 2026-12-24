"""Middleware applying rotated/cleared HttpOnly auth cookies after DRF auth runs."""
from apps.authentication.cookies import clear_auth_cookies, set_auth_cookies


class AuthCookieMiddleware:
    """
    Flushes cookie updates queued by CookieJWTAuthentication onto the HTTP response.

    This avoids performing authentication or token rotation inside middleware directly,
    while allowing centralized automatic renewal during normal DRF API requests.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(request, "_clear_auth_cookies", False):
            clear_auth_cookies(response)
        pending = getattr(request, "_pending_auth_cookies", None)
        if pending:
            access_token, refresh_token = pending
            set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)
        return response
