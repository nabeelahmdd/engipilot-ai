"""Disabled-by-default email registration and recovery request boundaries."""

import logging
from ipaddress import ip_address

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError
from django.http import HttpRequest, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from modules.accounts.identity import (
    InvalidChallenge,
    complete_challenge,
    issue_challenge,
)
from modules.accounts.managers import normalize_email
from modules.accounts.models import IdentityPurpose
from modules.accounts.rate_limits import consume_attempt
from modules.core.http import json_object

logger = logging.getLogger(__name__)


def limited(request: HttpRequest, namespace: str, limit: int, seconds: int) -> bool:
    try:
        address = str(ip_address(request.META.get("REMOTE_ADDR", "")))
    except ValueError:
        return True
    return not consume_attempt(namespace, address, limit=limit, seconds=seconds)


def request_proof(request: HttpRequest, purpose: IdentityPurpose) -> JsonResponse:
    if not settings.INVENTORY_EMAIL_IDENTITY_ENABLED:
        return JsonResponse({"detail": "Email identity unavailable."}, status=503)
    if limited(request, "identity-request-ip", 10, 3600):
        return JsonResponse({"detail": "Too many attempts."}, status=429)
    try:
        data = json_object(request, frozenset({"email"}))
        email = normalize_email(data["email"])
        if not email or len(email) > 254:
            raise ValueError("Invalid email.")
    except (ValueError, ValidationError):
        return JsonResponse({"detail": "Invalid email."}, status=400)
    # Recipient budget is shared across registration and recovery.
    if consume_attempt("identity-recipient", email, limit=3, seconds=3600):
        token = issue_challenge(email, purpose)
        if token is not None:
            try:
                send_mail(
                    "Inventory account verification",
                    f"Your {purpose.label.lower()} token: {token}\n"
                    "Expires in 15 minutes. Ignore if you did not request it.",
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                )
            except Exception:
                # Do not expose delivery failures or log recipients/secrets.
                logger.warning("Identity email delivery failed.")
    return JsonResponse({"detail": "If eligible, an email will be sent."}, status=202)


def confirm_proof(request: HttpRequest, purpose: IdentityPurpose) -> JsonResponse:
    if not settings.INVENTORY_EMAIL_IDENTITY_ENABLED:
        return JsonResponse({"detail": "Email identity unavailable."}, status=503)
    if limited(request, "identity-confirm-ip", 10, 60):
        return JsonResponse({"detail": "Too many attempts."}, status=429)
    try:
        data = json_object(request, frozenset({"token", "password"}))
        complete_challenge(
            token=data["token"], password=data["password"], purpose=purpose
        )
    except (InvalidChallenge, IntegrityError, ValueError):
        return JsonResponse({"detail": "Invalid or expired proof."}, status=400)
    except ValidationError:
        return JsonResponse(
            {"detail": "Password does not meet requirements."}, status=400
        )
    return JsonResponse({"detail": "Completed."})


@never_cache
@require_POST
@csrf_protect
def registration_request(request: HttpRequest) -> JsonResponse:
    return request_proof(request, IdentityPurpose.REGISTER)


@never_cache
@require_POST
@csrf_protect
def registration_confirm(request: HttpRequest) -> JsonResponse:
    return confirm_proof(request, IdentityPurpose.REGISTER)


@never_cache
@require_POST
@csrf_protect
def recovery_request(request: HttpRequest) -> JsonResponse:
    return request_proof(request, IdentityPurpose.RESET)


@never_cache
@require_POST
@csrf_protect
def recovery_confirm(request: HttpRequest) -> JsonResponse:
    return confirm_proof(request, IdentityPurpose.RESET)
