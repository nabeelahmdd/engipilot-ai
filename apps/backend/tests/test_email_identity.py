from datetime import timedelta

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import Client, override_settings
from django.utils import timezone

from modules.accounts.identity import (
    InvalidChallenge,
    complete_challenge,
    digest,
    issue_challenge,
    purge_expired_challenges,
)
from modules.accounts.models import IdentityChallenge, IdentityPurpose, User

pytestmark = pytest.mark.django_db

PASSWORD = "Strong-example-password-438!"
NEW_PASSWORD = "New-example-password-928!"


def verified_user():
    return User.objects.create_user(
        "owner@example.com", PASSWORD, email_verified_at=timezone.now()
    )


def token_for(email, purpose):
    token = issue_challenge(email, purpose)
    assert token is not None
    return token


def test_registration_consumes_proof_and_never_stores_plaintext():
    token = token_for(" OWNER@example.com ", IdentityPurpose.REGISTER)
    challenge = IdentityChallenge.objects.get()
    assert challenge.token_digest == digest(token)
    assert challenge.token_digest != token
    assert not User.objects.exists()
    actor = complete_challenge(
        token=token, password=PASSWORD, purpose=IdentityPurpose.REGISTER
    )
    assert actor.email == "owner@example.com"
    assert actor.email_verified_at is not None
    assert actor.check_password(PASSWORD)
    challenge.refresh_from_db()
    assert challenge.consumed_at is not None
    with pytest.raises(InvalidChallenge):
        complete_challenge(
            token=token, password=NEW_PASSWORD, purpose=IdentityPurpose.REGISTER
        )


def test_registration_does_not_claim_existing_account():
    token = token_for("owner@example.com", IdentityPurpose.REGISTER)
    actor = User.objects.create_user("owner@example.com", PASSWORD)
    assert issue_challenge(actor.email, IdentityPurpose.REGISTER) is None
    with pytest.raises(InvalidChallenge):
        complete_challenge(
            token=token, password=NEW_PASSWORD, purpose=IdentityPurpose.REGISTER
        )
    actor.refresh_from_db()
    assert actor.check_password(PASSWORD)
    assert actor.email_verified_at is None


def test_wrong_purpose_and_weak_password_do_not_consume_proof():
    token = token_for("owner@example.com", IdentityPurpose.REGISTER)
    with pytest.raises(InvalidChallenge):
        complete_challenge(
            token=token, password=PASSWORD, purpose=IdentityPurpose.RESET
        )
    with pytest.raises(ValidationError):
        complete_challenge(
            token=token, password="1234", purpose=IdentityPurpose.REGISTER
        )
    assert IdentityChallenge.objects.get().consumed_at is None
    assert not User.objects.exists()


def test_expiry_and_cleanup():
    token = token_for("owner@example.com", IdentityPurpose.REGISTER)
    now = timezone.now()
    IdentityChallenge.objects.update(
        created_at=now - timedelta(days=4),
        expires_at=now - timedelta(days=3),
    )
    with pytest.raises(InvalidChallenge):
        complete_challenge(
            token=token, password=PASSWORD, purpose=IdentityPurpose.REGISTER
        )
    assert purge_expired_challenges() == 1


def test_reset_invalidates_other_proofs_and_sessions():
    actor = verified_user()
    token = token_for(actor.email, IdentityPurpose.RESET)
    other = token_for(actor.email, IdentityPurpose.RESET)
    client = Client()
    with override_settings(INVENTORY_WEB_LOGIN_ENABLED=True):
        response = client.post(
            "/api/v1/auth/login/",
            {"email": actor.email, "password": PASSWORD},
            content_type="application/json",
        )
        assert response.status_code == 200
    complete_challenge(
        token=token, password=NEW_PASSWORD, purpose=IdentityPurpose.RESET
    )
    actor.refresh_from_db()
    assert actor.auth_version == 2
    assert actor.check_password(NEW_PASSWORD)
    assert client.get("/api/v1/auth/me/").status_code == 401
    with pytest.raises(InvalidChallenge):
        complete_challenge(
            token=other, password=PASSWORD, purpose=IdentityPurpose.RESET
        )


def test_recovery_requires_verified_active_non_admin():
    actor = User.objects.create_user("owner@example.com", PASSWORD)
    assert issue_challenge(actor.email, IdentityPurpose.RESET) is None
    actor.email_verified_at = timezone.now()
    actor.is_active = False
    actor.save()
    assert issue_challenge(actor.email, IdentityPurpose.RESET) is None
    actor.is_active = True
    actor.is_staff = True
    actor.save()
    assert issue_challenge(actor.email, IdentityPurpose.RESET) is None


def csrf_header(client):
    response = client.get("/api/v1/auth/csrf/")
    return {"HTTP_X_CSRFTOKEN": response.json()["csrf_token"]}


def test_email_identity_disabled_by_default():
    client = Client()
    with override_settings(INVENTORY_EMAIL_IDENTITY_ENABLED=False):
        response = client.post(
            "/api/v1/auth/register/request/",
            {"email": "owner@example.com"},
            content_type="application/json",
        )
    assert response.status_code == 503
    assert not IdentityChallenge.objects.exists()


@override_settings(INVENTORY_EMAIL_IDENTITY_ENABLED=True)
def test_request_csrf_generic_response_and_recipient_budget():
    client = Client(enforce_csrf_checks=True)
    url = "/api/v1/auth/register/request/"
    data = {"email": "owner@example.com"}
    denied = client.post(url, data, content_type="application/json")
    assert denied.status_code == 403
    for _ in range(4):
        response = client.post(
            url, data, content_type="application/json", **csrf_header(client)
        )
        assert response.status_code == 202
        assert response.json() == {"detail": "If eligible, an email will be sent."}
    assert IdentityChallenge.objects.count() == 3
    assert len(mail.outbox) == 3
    assert "token:" in mail.outbox[0].body
    assert "token" not in response.json()


@override_settings(INVENTORY_EMAIL_IDENTITY_ENABLED=True)
def test_confirm_api_and_existing_email_response():
    client = Client(enforce_csrf_checks=True)
    token = token_for("owner@example.com", IdentityPurpose.REGISTER)
    url = "/api/v1/auth/register/confirm/"
    data = {"token": token, "password": PASSWORD}
    denied = client.post(url, data, content_type="application/json")
    assert denied.status_code == 403
    response = client.post(
        url, data, content_type="application/json", **csrf_header(client)
    )
    assert response.status_code == 200
    replay = client.post(
        url, data, content_type="application/json", **csrf_header(client)
    )
    assert replay.status_code == 400
    response = client.post(
        "/api/v1/auth/register/request/",
        {"email": "owner@example.com"},
        content_type="application/json",
        **csrf_header(client),
    )
    assert response.status_code == 202
    assert IdentityChallenge.objects.count() == 1
