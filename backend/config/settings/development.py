"""Development settings."""

from .base import *  # noqa: F403, F401

DEBUG = True

if not SECRET_KEY:
    SECRET_KEY = "dev-only-insecure-secret-key-do-not-use-in-production-000000"

if not JWT_SECRET_KEY:
    JWT_SECRET_KEY = "dev-only-insecure-jwt-secret-do-not-use-in-production-00"

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0,backend")

AUTH_COOKIE_SECURE = env_bool("AUTH_COOKIE_SECURE", False)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", False)

# Allow browsable API in development
REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [  # noqa: F405
    "rest_framework.renderers.JSONRenderer",
    "rest_framework.renderers.BrowsableAPIRenderer",
]
