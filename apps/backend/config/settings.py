"""Single settings module with explicit environment boundaries."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENVIRONMENT = os.environ.get("DJANGO_ENV", "local")
if ENVIRONMENT not in {"local", "test", "production"}:
    raise ImproperlyConfigured("DJANGO_ENV must be local, test or production")
if ENVIRONMENT == "local":
    load_dotenv(BASE_DIR / ".env", override=False)


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"{name} is required")
    return value


def csv_setting(name: str, default: str = "") -> list[str]:
    return [
        value.strip()
        for value in os.environ.get(name, default).split(",")
        if value.strip()
    ]


DEBUG = (
    ENVIRONMENT == "local" and os.environ.get("DJANGO_DEBUG", "false").lower() == "true"
)
SECRET_KEY = (
    "test-only-inventory-platform-key-not-for-deployment"
    if ENVIRONMENT == "test"
    else required("DJANGO_SECRET_KEY")
)
ALLOWED_HOSTS = csv_setting("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = csv_setting("DJANGO_CSRF_TRUSTED_ORIGINS")
if ENVIRONMENT == "production":
    if len(SECRET_KEY) < 50:
        raise ImproperlyConfigured(
            "Production DJANGO_SECRET_KEY must be at least 50 characters"
        )
    ALLOWED_HOSTS = csv_setting("DJANGO_ALLOWED_HOSTS")
    if not ALLOWED_HOSTS or any("*" in host for host in ALLOWED_HOSTS):
        raise ImproperlyConfigured("Production requires explicit DJANGO_ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "modules.core.apps.CoreConfig",
    "modules.accounts.apps.AccountsConfig",
    "modules.organizations.apps.OrganizationsConfig",
    "modules.billing.apps.BillingConfig",
    "modules.catalog.apps.CatalogConfig",
    "modules.inventory.apps.InventoryConfig",
    "modules.purchases.apps.PurchasesConfig",
    "modules.sales.apps.SalesConfig",
    "modules.imports.apps.ImportsConfig",
    "modules.analytics.apps.AnalyticsConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "modules.accounts.session_middleware.AuthVersionMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
AUTH_USER_MODEL = "accounts.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

if ENVIRONMENT == "test":
    db_name = "inventory_platform_test"
    db_user = os.environ.get("DJANGO_TEST_DATABASE_USER", "inventory_platform")
    db_password = os.environ.get("DJANGO_TEST_DATABASE_PASSWORD", "test_only")
    db_host = os.environ.get("DJANGO_TEST_DATABASE_HOST", "127.0.0.1")
    db_port = os.environ.get("DJANGO_TEST_DATABASE_PORT", "5437")
    if db_host not in {"127.0.0.1", "localhost", "::1"}:
        raise ImproperlyConfigured("Test database must be local and isolated")
    if db_port not in {"5437", "5432"}:
        raise ImproperlyConfigured("Test database must use its dedicated port")
    if db_port == "5432" and os.environ.get("CI") != "true":
        raise ImproperlyConfigured("Port 5432 is reserved for CI")
else:
    db_name = required("DJANGO_DATABASE_NAME")
    db_user = required("DJANGO_DATABASE_USER")
    db_password = required("DJANGO_DATABASE_PASSWORD")
    db_host = required("DJANGO_DATABASE_HOST")
    db_port = os.environ.get("DJANGO_DATABASE_PORT", "5436")
    if db_name in {"inventory_platform_test", "inventory_platform_test_run"}:
        raise ImproperlyConfigured("Non-test settings cannot use the test database")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": db_name,
        "USER": db_user,
        "PASSWORD": db_password,
        "HOST": db_host,
        "PORT": db_port,
        "CONN_MAX_AGE": 0,
        "TEST": {"NAME": "inventory_platform_test_run"},
    },
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation."
        "UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = ENVIRONMENT == "production"
CSRF_COOKIE_SECURE = ENVIRONMENT == "production"
SECURE_SSL_REDIRECT = ENVIRONMENT == "production"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"


# Enable only after verified account provisioning and trusted ingress are configured.
INVENTORY_WEB_LOGIN_ENABLED = (
    os.environ.get("INVENTORY_WEB_LOGIN_ENABLED", "false").lower() == "true"
)
SESSION_COOKIE_NAME = "inventory_sessionid"
CSRF_COOKIE_NAME = "inventory_csrftoken"
SESSION_COOKIE_AGE = 60 * 60 * 12


# Keep disabled until delivery, abuse prevention and ingress are operational.
INVENTORY_EMAIL_IDENTITY_ENABLED = (
    os.environ.get("INVENTORY_EMAIL_IDENTITY_ENABLED", "false").lower() == "true"
)
if ENVIRONMENT == "production" and INVENTORY_EMAIL_IDENTITY_ENABLED:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = required("DJANGO_EMAIL_HOST")
    EMAIL_HOST_USER = required("DJANGO_EMAIL_USER")
    EMAIL_HOST_PASSWORD = required("DJANGO_EMAIL_PASSWORD")
    DEFAULT_FROM_EMAIL = required("DJANGO_DEFAULT_FROM_EMAIL")
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_TIMEOUT = 10
