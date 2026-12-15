from datetime import timedelta

import pytest
from django.test import Client, override_settings
from django.utils import timezone

from modules.accounts.models import LoginAttemptBucket, User
from modules.accounts.rate_limits import consume_attempt, purge_expired_attempts
from modules.organizations.models import Organization, OrganizationMembership
from tests.organization_fixtures import make_member, make_org

pytestmark = pytest.mark.django_db

PASSWORD = "Safe-example-password-123!"


def make_user(email="owner@example.com", *, verified=True):
    return User.objects.create_user(
        email,
        PASSWORD,
        email_verified_at=timezone.now() if verified else None,
    )


def csrf_header(client):
    response = client.get("/api/v1/auth/csrf/")
    return {"HTTP_X_CSRFTOKEN": response.json()["csrf_token"]}


def login(client, email="owner@example.com", password=PASSWORD):
    return client.post(
        "/api/v1/auth/login/",
        {"email": email, "password": password},
        content_type="application/json",
        **csrf_header(client),
    )


def organization_data():
    return {
        "name": "My store",
        "slug": "my-store",
        "country_code": "IN",
        "currency_code": "INR",
        "timezone": "Asia/Kolkata",
    }


def test_login_disabled_by_default():
    make_user()
    with override_settings(INVENTORY_WEB_LOGIN_ENABLED=False):
        assert login(Client(enforce_csrf_checks=True)).status_code == 503


@override_settings(INVENTORY_WEB_LOGIN_ENABLED=True)
def test_login_csrf_session_and_logout():
    actor = make_user()
    client = Client(enforce_csrf_checks=True)
    assert client.get("/api/v1/auth/me/").status_code == 401
    denied = client.post(
        "/api/v1/auth/login/",
        {"email": actor.email, "password": PASSWORD},
        content_type="application/json",
    )
    assert denied.status_code == 403
    assert login(client, " OWNER@EXAMPLE.COM ").status_code == 200
    assert client.get("/api/v1/auth/me/").json()["uuid"] == str(actor.uuid)
    assert client.cookies["inventory_sessionid"]["httponly"]
    assert client.post("/api/v1/auth/logout/").status_code == 403
    assert client.post("/api/v1/auth/logout/", **csrf_header(client)).status_code == 200
    assert client.get("/api/v1/auth/me/").status_code == 401


@override_settings(INVENTORY_WEB_LOGIN_ENABLED=True)
def test_invalid_and_unverified_accounts_have_same_response():
    make_user(verified=False)
    client = Client(enforce_csrf_checks=True)
    first = login(client)
    second = login(client, "unknown@example.com")
    assert first.status_code == second.status_code == 401
    assert first.json() == second.json()


@override_settings(INVENTORY_WEB_LOGIN_ENABLED=True)
def test_version_change_revokes_session():
    actor = make_user()
    client = Client(enforce_csrf_checks=True)
    assert login(client).status_code == 200
    User.objects.filter(pk=actor.pk).update(auth_version=2)
    assert client.get("/api/v1/auth/me/").status_code == 401


@override_settings(INVENTORY_WEB_LOGIN_ENABLED=True)
def test_login_attempt_limit_is_shared():
    make_user()
    for _ in range(5):
        assert login(Client(), password="wrong-password").status_code == 401
    assert login(Client()).status_code == 429


def test_counter_reset_and_cleanup():
    assert consume_attempt("test", "value", limit=1, seconds=60)
    assert not consume_attempt("test", "value", limit=1, seconds=60)
    LoginAttemptBucket.objects.update(
        window_start=timezone.now() - timedelta(minutes=2)
    )
    assert consume_attempt("test", "value", limit=1, seconds=60)
    LoginAttemptBucket.objects.update(window_start=timezone.now() - timedelta(days=3))
    assert purge_expired_attempts() == 1


@override_settings(INVENTORY_WEB_LOGIN_ENABLED=True)
def test_onboarding_creates_owner_and_no_subscription():
    actor = make_user()
    client = Client(enforce_csrf_checks=True)
    assert login(client).status_code == 200
    url = "/api/v1/organizations/"
    denied = client.post(url, organization_data(), content_type="application/json")
    assert denied.status_code == 403
    response = client.post(
        url, organization_data(), content_type="application/json", **csrf_header(client)
    )
    assert response.status_code == 201
    organization = Organization.objects.get(uuid=response.json()["uuid"])
    membership = OrganizationMembership.objects.get(
        organization=organization, user=actor
    )
    assert membership.role.code == "OWNER"
    assert not organization.subscriptions.exists()
    assert client.get(url).json()["results"][0]["uuid"] == str(organization.uuid)


@override_settings(INVENTORY_WEB_LOGIN_ENABLED=True)
def test_organization_list_is_scoped_and_rejects_role_injection():
    actor = make_user()
    visible = make_org("visible")
    make_member(visible, actor)
    make_org("hidden")
    client = Client(enforce_csrf_checks=True)
    assert login(client).status_code == 200
    url = "/api/v1/organizations/"
    assert [item["slug"] for item in client.get(url).json()["results"]] == ["visible"]
    data = organization_data() | {"role": "OWNER", "organization_id": "1"}
    denied = client.post(
        url, data, content_type="application/json", **csrf_header(client)
    )
    assert denied.status_code == 400
    assert not Organization.objects.filter(slug="my-store").exists()
