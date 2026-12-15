"""Revoke web sessions when the account authentication version changes."""

from collections.abc import Callable

from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse

from modules.accounts.models import User

SESSION_VERSION_KEY = "inventory_auth_version"


class AuthVersionMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        actor = request.user
        if actor.is_authenticated and (
            not isinstance(actor, User)
            or not actor.is_active
            or actor.email_verified_at is None
            or request.session.get(SESSION_VERSION_KEY) != actor.auth_version
        ):
            logout(request)
        return self.get_response(request)
