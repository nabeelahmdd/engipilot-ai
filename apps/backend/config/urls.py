"""Versioned same-origin web session and onboarding endpoints."""

from django.urls import URLPattern, URLResolver, path

from modules.accounts.views import csrf, session_login, session_logout, session_me
from modules.organizations.views import organizations

urlpatterns: list[URLPattern | URLResolver] = [
    path("api/v1/auth/csrf/", csrf),
    path("api/v1/auth/login/", session_login),
    path("api/v1/auth/me/", session_me),
    path("api/v1/auth/logout/", session_logout),
    path("api/v1/organizations/", organizations),
]
