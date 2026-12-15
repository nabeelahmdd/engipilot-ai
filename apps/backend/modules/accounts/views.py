"""Same-origin web session endpoints for verified, provisioned accounts."""

from ipaddress import ip_address

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.http import HttpRequest, JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from modules.accounts.managers import normalize_email
from modules.accounts.models import User
from modules.accounts.rate_limits import consume_attempt
from modules.accounts.session_middleware import SESSION_VERSION_KEY
from modules.core.http import json_object


@never_cache
@require_GET
@ensure_csrf_cookie
def csrf(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"csrf_token": get_token(request)})


@never_cache
@require_POST
@csrf_protect
def session_login(request: HttpRequest) -> JsonResponse:
    if not settings.INVENTORY_WEB_LOGIN_ENABLED:
        return JsonResponse({"detail": "Login unavailable."}, status=503)
    try:
        # Never trust X-Forwarded-For supplied by a client.
        address = str(ip_address(request.META.get("REMOTE_ADDR", "")))
    except ValueError:
        return JsonResponse({"detail": "Login unavailable."}, status=503)
    if not consume_attempt("login-ip", address, limit=10, seconds=60):
        return JsonResponse({"detail": "Too many attempts."}, status=429)
    try:
        data = json_object(request, frozenset({"email", "password"}))
        email = normalize_email(data["email"])
        password = data["password"]
        if not email or len(email) > 254 or not 1 <= len(password) <= 1024:
            raise ValueError("Invalid credentials.")
    except (ValidationError, ValueError):
        return JsonResponse({"detail": "Invalid credentials."}, status=400)
    if not consume_attempt("login-email", email, limit=5, seconds=900):
        return JsonResponse({"detail": "Too many attempts."}, status=429)
    actor = authenticate(request, username=email, password=password)
    if not isinstance(actor, User) or actor.email_verified_at is None:
        return JsonResponse({"detail": "Invalid credentials."}, status=401)
    request.session.cycle_key()
    login(request, actor)
    request.session[SESSION_VERSION_KEY] = actor.auth_version
    return JsonResponse({"uuid": str(actor.uuid), "email": actor.email})


@never_cache
@require_GET
def session_me(request: HttpRequest) -> JsonResponse:
    actor = request.user
    if not isinstance(actor, User) or not actor.is_authenticated:
        return JsonResponse({"detail": "Authentication required."}, status=401)
    return JsonResponse(
        {
            "uuid": str(actor.uuid),
            "email": actor.email,
            "first_name": actor.first_name,
            "last_name": actor.last_name,
        }
    )


@never_cache
@require_POST
@csrf_protect
def session_logout(request: HttpRequest) -> JsonResponse:
    logout(request)
    return JsonResponse({"detail": "Logged out."})
