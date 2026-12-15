"""Authenticated organization onboarding and membership discovery."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.http import HttpRequest, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from modules.accounts.models import User
from modules.accounts.rate_limits import consume_attempt
from modules.core.http import json_object
from modules.organizations.models import OrganizationMembership
from modules.organizations.onboarding import create_organization


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def organizations(request: HttpRequest) -> JsonResponse:
    actor = request.user
    if not isinstance(actor, User) or not actor.is_authenticated:
        return JsonResponse({"detail": "Authentication required."}, status=401)
    if request.method == "GET":
        memberships = (
            OrganizationMembership.objects.filter(
                user=actor,
                status="active",
                role__scope="organization",
                organization__status="active",
                organization__archived_at__isnull=True,
            )
            .select_related("organization", "role")
            .order_by("organization__name", "pk")[:100]
        )
        return JsonResponse(
            {
                "results": [
                    {
                        "uuid": str(item.organization.uuid),
                        "name": item.organization.name,
                        "slug": item.organization.slug,
                        "role": item.role.code,
                    }
                    for item in memberships
                ]
            }
        )
    if not consume_attempt("onboard-user", str(actor.uuid), limit=5, seconds=3600):
        return JsonResponse({"detail": "Too many attempts."}, status=429)
    try:
        data = json_object(
            request,
            frozenset({"name", "slug", "country_code", "currency_code", "timezone"}),
        )
        organization = create_organization(
            actor=actor,
            name=data["name"],
            slug=data["slug"],
            country_code=data["country_code"],
            currency_code=data["currency_code"],
            timezone_name=data["timezone"],
        )
    except (ValueError, ValidationError):
        return JsonResponse({"detail": "Invalid organization data."}, status=400)
    except IntegrityError:
        return JsonResponse({"detail": "Organization conflict."}, status=409)
    except PermissionDenied:
        return JsonResponse({"detail": "Permission denied."}, status=403)
    return JsonResponse(
        {"uuid": str(organization.uuid), "slug": organization.slug}, status=201
    )
