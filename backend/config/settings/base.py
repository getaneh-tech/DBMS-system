"""Base Django settings shared across all environments."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(key: str, default: bool = False) -> bool:
    return os.getenv(key, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(key: str, default: str = "") -> list[str]:
    raw = os.getenv(key, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "corsheaders",
    "django_filters",
    "drf_spectacular",
    "django_celery_beat",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.tenants",
    "apps.permissions",
    "apps.audit",
    "apps.authentication",
    "apps.businesses",
    "apps.employees",
    "apps.categories",
    "apps.products",
    "apps.customers",
    "apps.cart",
    "apps.inventory",
    "apps.orders",
    "apps.payments",
    "apps.deliveries",
    "apps.notifications",
    "apps.suppliers",
    "apps.expenses",
    "apps.pos",
    "apps.reports",
    "apps.platform",
    "apps.engagement",
    "apps.returns",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.authentication.middleware.AuthCookieMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database (PostgreSQL)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "dbms_dev"),
        "USER": os.getenv("POSTGRES_USER", "dbms_user"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "60")),
        "OPTIONS": {"connect_timeout": 5},
    }
}

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Password Hashing (Argon2 primary)
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Localization (Ethiopia defaults)
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("DEFAULT_TIME_ZONE", "Africa/Addis_Ababa")
USE_I18N = True
USE_TZ = True
DEFAULT_COUNTRY_CODE = os.getenv("DEFAULT_COUNTRY_CODE", "ET")
DEFAULT_CURRENCY_CODE = os.getenv("DEFAULT_CURRENCY_CODE", "ETB")

# Static & Media
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Private verification documents are stored outside public MEDIA_ROOT and only served via authorized API views.
PRIVATE_MEDIA_ROOT = Path(os.getenv("PRIVATE_MEDIA_ROOT", str(BASE_DIR / "private_media")))
INVITATION_TOKEN_TTL_DAYS = int(os.getenv("INVITATION_TOKEN_TTL_DAYS", "7"))
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Cache / Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

# Celery
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# CORS & CSRF (mandatory frontend origins: Admin 8080, Business 8070, Marketplace 8060)
DEFAULT_FRONTEND_ORIGINS = (
    "http://localhost:8080,http://127.0.0.1:8080,"
    "http://localhost:8070,http://127.0.0.1:8070,"
    "http://localhost:8060,http://127.0.0.1:8060"
)
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", DEFAULT_FRONTEND_ORIGINS)
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
    "x-tenant-id",
]

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", DEFAULT_FRONTEND_ORIGINS)
CSRF_COOKIE_HTTPONLY = False  # Frontend must read CSRF cookie to send X-CSRFToken
CSRF_COOKIE_NAME = "csrftoken"
CSRF_HEADER_NAME = "HTTP_X_CSRFTOKEN"
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", False)
CSRF_COOKIE_SAMESITE = os.getenv("CSRF_COOKIE_SAMESITE", "Lax")

# JWT & Auth Cookies
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = "HS256"
JWT_ISSUER = os.getenv("JWT_ISSUER", "dbms-platform")
JWT_AUDIENCE = os.getenv("JWT_AUDIENCE", "dbms-web-clients")
JWT_ACCESS_TOKEN_LIFETIME_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", "15"))
JWT_REFRESH_TOKEN_LIFETIME_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_LIFETIME_DAYS", "30"))
JWT_REFRESH_GRACE_SECONDS = int(os.getenv("JWT_REFRESH_GRACE_SECONDS", "15"))

AUTH_COOKIE_ACCESS_NAME = os.getenv("AUTH_COOKIE_ACCESS_NAME", "dbms_access")
AUTH_COOKIE_REFRESH_NAME = os.getenv("AUTH_COOKIE_REFRESH_NAME", "dbms_refresh")
AUTH_COOKIE_SECURE = env_bool("AUTH_COOKIE_SECURE", False)
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "Lax")
AUTH_COOKIE_DOMAIN = os.getenv("AUTH_COOKIE_DOMAIN") or None
AUTH_COOKIE_PATH = os.getenv("AUTH_COOKIE_PATH", "/")
CART_COOKIE_NAME = os.getenv("CART_COOKIE_NAME", "dbms_cart")
CART_COOKIE_MAX_AGE_DAYS = int(os.getenv("CART_COOKIE_MAX_AGE_DAYS", "30"))

# Google OAuth / OIDC
GOOGLE_OAUTH_CLIENT_ID = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
GOOGLE_OAUTH_ALLOWED_ISSUERS = env_list(
    "GOOGLE_OAUTH_ALLOWED_ISSUERS", "https://accounts.google.com,accounts.google.com"
)

# Action tokens (email verification, password reset)
EMAIL_VERIFICATION_TOKEN_TTL_HOURS = int(os.getenv("EMAIL_VERIFICATION_TOKEN_TTL_HOURS", "24"))
PASSWORD_RESET_TOKEN_TTL_HOURS = int(os.getenv("PASSWORD_RESET_TOKEN_TTL_HOURS", "1"))
ADMIN_FRONTEND_URL = os.getenv("ADMIN_FRONTEND_URL", "http://localhost:8080").rstrip("/")
BUSINESS_FRONTEND_URL = os.getenv("BUSINESS_FRONTEND_URL", "http://localhost:8070").rstrip("/")
MARKETPLACE_FRONTEND_URL = os.getenv("MARKETPLACE_FRONTEND_URL", "http://localhost:8060").rstrip("/")
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", MARKETPLACE_FRONTEND_URL).rstrip("/")

# Email
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@dbms.local")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")

# DRF Configuration
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.authentication.backends.CookieJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "common.pagination.StandardResultsSetPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "common.exceptions.custom_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/hour",
        "user": "600/hour",
        "login": "10/minute",
        "register": "10/hour",
        "password_reset": "5/hour",
        "google_auth": "20/minute",
    },
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
}

# OpenAPI Documentation
SPECTACULAR_SETTINGS = {
    "TITLE": "DBMS Platform API",
    "DESCRIPTION": (
        "Digital Business Management System (DBMS) Phase 1 Foundation API. "
        "Authentication uses HttpOnly JWT cookies (`dbms_access`, 15 min TTL, and "
        "`dbms_refresh`, 30 day TTL). Expired access tokens are renewed centrally "
        "server-side with atomic refresh rotation and reuse detection. "
        "State-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`) require a valid "
        "`X-CSRFToken` header matching the `csrftoken` cookie obtained from "
        "`GET /api/v1/auth/csrf/`. Tenant-scoped endpoints accept an optional "
        "`X-Tenant-ID` header, which is always verified server-side against active memberships."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "TenantStatusEnum": "apps.tenants.models.TenantStatus",
        "MembershipStatusEnum": "apps.tenants.models.MembershipStatus",
        "AccountStatusEnum": "apps.accounts.models.AccountStatus",
        "PermissionScopeEnum": "apps.permissions.models.PermissionScope",
        "PermissionEffectEnum": "apps.permissions.models.PermissionEffect",
        "AuditOutcomeEnum": "apps.audit.models.AuditOutcome",
        "VerificationStatusEnum": "apps.businesses.models.VerificationStatus",
        "DocumentTypeEnum": "apps.businesses.models.DocumentType",
        "DocumentStatusEnum": "apps.businesses.models.DocumentStatus",
        "InvitationStatusEnum": "apps.employees.models.InvitationStatus",
        "ProductStatusEnum": "apps.products.models.ProductStatus",
        "ParentOrderStatusEnum": "apps.orders.models.ParentOrderStatus",
        "OrderPaymentStatusEnum": "apps.orders.models.OrderPaymentStatus",
        "SellerOrderStatusEnum": "apps.orders.models.SellerOrderStatus",
        "PaymentStatusEnum": "apps.payments.models.PaymentStatus",
        "PaymentProviderEnum": "apps.payments.models.PaymentProvider",
        "ShipmentStatusEnum": "apps.deliveries.models.ShipmentStatus",
        "FulfillmentTypeEnum": "apps.deliveries.models.FulfillmentType",
        "PurchaseOrderStatusEnum": "apps.suppliers.models.PurchaseOrderStatus",
        "PurchasePaymentStatusEnum": "apps.suppliers.models.PurchasePaymentStatus",
        "POSSessionStatusEnum": "apps.pos.models.POSSessionStatus",
        "POSTenderMethodEnum": "apps.pos.models.POSTenderMethod",
        "POSSaleStatusEnum": "apps.pos.models.POSSaleStatus",
        "DisputeStatusEnum": "apps.platform.models.DisputeStatus",
        "ComplaintStatusEnum": "apps.engagement.models.ComplaintStatus",
        "ComplaintCategoryEnum": "apps.engagement.models.ComplaintCategory",
        "ReturnStatusEnum": "apps.returns.models.ReturnStatus",
        "ReturnReasonEnum": "apps.returns.models.ReturnReason",
        "RefundStatusEnum": "apps.returns.models.RefundStatus",
        "CommissionStatusEnum": "apps.platform.models.CommissionStatus",
        "SubscriptionStatusEnum": "apps.platform.models.SubscriptionStatus",
    },
    "TAGS": [
        {"name": "Authentication", "description": "Cookie JWT auth, Google OIDC, CSRF, recovery, verification."},
        {"name": "Users", "description": "User profiles and account lifecycle endpoints."},
        {"name": "Tenants", "description": "Business tenants and authorized membership retrieval."},
        {"name": "Businesses", "description": "Business registration, profiles, verification, documents, and branches."},
        {"name": "Employees", "description": "Tenant-scoped employee invitations, profiles, branch and role assignments."},
        {"name": "Categories", "description": "Marketplace product category hierarchy and administration."},
        {"name": "Products", "description": "Tenant-scoped product catalog and public marketplace discovery."},
        {"name": "Customers", "description": "Customer marketplace profile and saved delivery addresses."},
        {"name": "Cart", "description": "Multi-vendor shopping cart with authoritative server-side totals."},
        {"name": "Inventory", "description": "Branch-aware stock balances, reservations, and movement ledger."},
        {"name": "Orders", "description": "Multi-vendor checkout, seller sub-orders, and order lifecycle."},
        {"name": "Payments", "description": "Provider-independent payment initiation, verification, and webhooks."},
        {"name": "Deliveries", "description": "Tenant delivery options, shipments, and tracking events."},
        {"name": "Notifications", "description": "Customer and business transaction notifications."},
        {"name": "Suppliers", "description": "Tenant supplier directory, purchase orders, and goods receipts."},
        {"name": "Expenses", "description": "Tenant expense categories and operational expense tracking."},
        {"name": "POS", "description": "Point of Sale cash sessions, sales, receipts, and inventory sync."},
        {"name": "Reports", "description": "Tenant financial summaries, profit & loss, and operational analytics."},
        {"name": "Platform", "description": "Platform administration settings, analytics, and dispute resolution."},
        {"name": "Engagement", "description": "Customer favorites, verified product reviews, and complaints."},
        {"name": "Returns", "description": "Customer return requests, seller review, inventory restoration, and refunds."},
        {"name": "Permissions", "description": "Permission-Based Access Control (PBAC) management."},
        {"name": "Audit", "description": "Immutable security and governance audit logs."},
    ],
}

# Structured Logging (never log passwords, tokens, or cookies)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "[{asctime}] {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "apps": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
    },
}

# Security Headers
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
