"""Google OAuth 2.0 / OpenID Connect identity token verification."""
from dataclasses import dataclass

from django.conf import settings
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token


class GoogleAuthError(Exception):
    """Raised when Google ID token verification fails."""


@dataclass(frozen=True)
class VerifiedGoogleIdentity:
    subject: str
    email: str
    email_verified: bool
    first_name: str
    last_name: str


def verify_google_identity_token(raw_id_token: str) -> VerifiedGoogleIdentity:
    """
    Validate a Google ID token server-side using google-auth.

    Verifies signature, issuer, audience, expiration, and email verification status.
    """
    client_id = settings.GOOGLE_OAUTH_CLIENT_ID
    if not client_id:
        raise GoogleAuthError("Google Sign-In is not configured on this server.")

    if not raw_id_token or not isinstance(raw_id_token, str):
        raise GoogleAuthError("A valid Google ID token is required.")

    try:
        id_info = google_id_token.verify_oauth2_token(
            raw_id_token,
            google_requests.Request(),
            audience=client_id,
        )
    except Exception as exc:
        raise GoogleAuthError("Invalid or expired Google identity token.") from exc

    issuer = id_info.get("iss")
    if issuer not in settings.GOOGLE_OAUTH_ALLOWED_ISSUERS:
        raise GoogleAuthError("Untrusted Google token issuer.")

    subject = id_info.get("sub")
    email = (id_info.get("email") or "").strip().lower()
    email_verified = bool(id_info.get("email_verified", False))

    if not subject or not email:
        raise GoogleAuthError("Google account did not provide required identity information.")

    if not email_verified:
        raise GoogleAuthError("Your Google email address must be verified to sign in.")

    return VerifiedGoogleIdentity(
        subject=subject,
        email=email,
        email_verified=email_verified,
        first_name=(id_info.get("given_name") or "").strip(),
        last_name=(id_info.get("family_name") or "").strip(),
    )
