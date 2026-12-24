"""Test settings using PostgreSQL and fast local cache."""
import os

from .base import *  # noqa: F403, F401

DEBUG = False
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "test-secret-key-for-automated-tests-only-1234567890")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "test-jwt-secret-key-for-automated-tests-12345678")

# Fast in-memory cache so throttling & tests don't require Redis during unit runs
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "dbms-test-cache",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
AUTH_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Relax default anon/user rates in tests except where explicitly tested
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # noqa: F405
    "anon": "10000/hour",
    "user": "10000/hour",
    "login": "1000/minute",
    "register": "1000/hour",
    "password_reset": "1000/hour",
    "google_auth": "1000/minute",
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
]
