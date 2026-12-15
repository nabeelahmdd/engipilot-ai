import hashlib
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.accounts.models import User
from modules.organizations.models import Invitation, Role
from tests.organization_fixtures import make_org, make_store

pytestmark = pytest.mark.django_db


def make_invitation():
    org = make_org()
    return Invitation(
        organization=org,
        store=make_store(org),
        role=Role.objects.get(code="CASHIER"),
        email="employee@example.com",
        token_digest=hashlib.sha256(b"test-token-not-a-real-secret").hexdigest(),
        expires_at=timezone.now() + timedelta(days=1),
        invited_by=User.objects.create_user("owner@example.com"),
    )


def test_valid_invitation_and_normalized_recipient() -> None:
    invite = make_invitation()
    invite.email = "EMPLOYEE@example.com"
    invite.full_clean()
    invite.save()
    assert invite.email == "employee@example.com"
    assert invite.status == "pending"
    assert invite.accepted_at is None


@pytest.mark.parametrize("recipient", ["missing", "both"])
def test_invitation_requires_exactly_one_recipient(recipient: str) -> None:
    invite = make_invitation()
    if recipient == "missing":
        invite.email = None
    else:
        invite.mobile = "+919876543210"
    with pytest.raises(ValidationError):
        invite.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        invite.save()


def test_invitation_rejects_wrong_scope_and_owner_role() -> None:
    invite = make_invitation()
    invite.role = Role.objects.get(code="ORG_ADMIN")
    with pytest.raises(ValidationError, match="store scope"):
        invite.full_clean()
    invite.store = None
    invite.role = Role.objects.get(code="OWNER")
    with pytest.raises(ValidationError, match="Ownership"):
        invite.full_clean()


def test_cross_tenant_invitation_rejected_by_database() -> None:
    invite = make_invitation()
    invite.store = make_store(make_org("other"))
    with pytest.raises(IntegrityError), transaction.atomic():
        invite.save()


def test_digest_and_accepted_state_constraints() -> None:
    invite = make_invitation()
    digest = invite.token_digest
    invite.token_digest = "plaintext"
    with pytest.raises(IntegrityError), transaction.atomic():
        invite.save()
    invite.token_digest = digest
    invite.status = "accepted"
    with pytest.raises(IntegrityError), transaction.atomic():
        invite.save()
    invite.accepted_by = User.objects.create_user("employee@example.com")
    invite.accepted_at = timezone.now()
    invite.full_clean()
    invite.save()
    assert invite.accepted_at is not None


def test_invitation_expiration_order() -> None:
    invite = make_invitation()
    invite.expires_at = timezone.now() - timedelta(days=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        invite.save()
