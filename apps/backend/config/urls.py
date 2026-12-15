"""Versioned same-origin web session and onboarding endpoints."""

from django.urls import URLPattern, URLResolver, path

from modules.accounts.identity_views import (
    recovery_confirm,
    recovery_request,
    registration_confirm,
    registration_request,
)
from modules.accounts.views import csrf, session_login, session_logout, session_me
from modules.organizations.views import organizations

urlpatterns: list[URLPattern | URLResolver] = [
    path("api/v1/auth/csrf/", csrf),
    path("api/v1/auth/login/", session_login),
    path("api/v1/auth/me/", session_me),
    path("api/v1/auth/logout/", session_logout),
    path("api/v1/auth/register/request/", registration_request),
    path("api/v1/auth/register/confirm/", registration_confirm),
    path("api/v1/auth/recovery/request/", recovery_request),
    path("api/v1/auth/recovery/confirm/", recovery_confirm),
    path("api/v1/organizations/", organizations),
]
