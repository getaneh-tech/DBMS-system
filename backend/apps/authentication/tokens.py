"""JWT creation, verification, and hashing utilities."""
import hashlib
import uuid
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone

import jwt
from django.conf import settings


class TokenValidationError(Exception):
    """Raised when a JWT is invalid or malformed."""


class TokenExpiredError(TokenValidationError):
    """Raised specifically when a JWT signature is valid but expired."""


def hash_token(raw_token: str) -> str:
    """Return a SHA-256 hex digest for secure database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(user) -> str:
    """Issue a short-lived signed JWT access token."""
    now = datetime.now(dt_timezone.utc)
    exp = now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_LIFETIME_MINUTES)
    payload = {
        "sub": str(user.id),
        "jti": str(uuid.uuid4()),
        "typ": "access",
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user, family_id: uuid.UUID, jti: uuid.UUID) -> tuple[str, datetime]:
    """Issue a long-lived signed JWT refresh token bound to a token family."""
    now = datetime.now(dt_timezone.utc)
    exp = now + timedelta(days=settings.JWT_REFRESH_TOKEN_LIFETIME_DAYS)
    payload = {
        "sub": str(user.id),
        "fid": str(family_id),
        "jti": str(jti),
        "typ": "refresh",
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, exp


def decode_jwt(raw_token: str, expected_type: str) -> dict:
    """Validate signature, issuer, audience, expiration, and token type."""
    try:
        payload = jwt.decode(
            raw_token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": ["sub", "jti", "typ", "iss", "aud", "iat", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenExpiredError("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenValidationError("Invalid authentication token.") from exc

    if payload.get("typ") != expected_type:
        raise TokenValidationError("Unexpected token type.")
    return payload
