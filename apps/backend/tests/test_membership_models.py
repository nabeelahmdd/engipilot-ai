import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.accounts.models import User
from modules.organizations.models import (
    OrganizationMembership,
    Role,
    StoreMembership,
)
from tests.organization_fixtures import make_member, make_org, make_store

pytestmark = pytest.mark.django_db


def make_assignment(member, store, code="CASHIER"):
    return StoreMembership(
        organization=member.organization,
        organization_membership=member,
        store=store,
        role=Role.objects.get(code=code),
    )


def test_multiple_store_assignments_and_roles() -> None:
    org = make_org()
    member = make_member(org, User.objects.create_user("staff@example.com"))
    first = make_assignment(member, make_store(org, "MAIN"), "STORE_MANAGER")
    second = make_assignment(member, make_store(org, "SECOND"))
    for assignment in (first, second):
        assignment.full_clean()
        assignment.save()
    assert member.store_memberships.count() == 2
    assert first.role.code != second.role.code


def test_duplicate_membership_and_assignment() -> None:
    org = make_org()
    user = User.objects.create_user("staff@example.com")
    member = make_member(org, user)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_member(org, user)
    store = make_store(org)
    make_assignment(member, store).save()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_assignment(member, store).save()


@pytest.mark.parametrize("mismatch", ["store", "membership"])
def test_cross_tenant_assignment_is_rejected_even_by_bulk_write(mismatch: str) -> None:
    first = make_org("first")
    second = make_org("second")
    user = User.objects.create_user("staff@example.com")
    member = make_member(first, user)
    store = make_store(first)
    assignment = make_assignment(member, store)
    if mismatch == "store":
        assignment.store = make_store(second)
    else:
        assignment.organization_membership = make_member(second, user)
    with pytest.raises(ValidationError):
        assignment.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        StoreMembership.objects.bulk_create([assignment])


def test_wrong_role_scope_rejected_by_validation() -> None:
    org = make_org()
    user = User.objects.create_user("staff@example.com")
    invalid = OrganizationMembership(
        organization=org, user=user, role=Role.objects.get(code="CASHIER")
    )
    with pytest.raises(ValidationError, match="organization scope"):
        invalid.full_clean()
    member = make_member(org, user)
    with pytest.raises(ValidationError, match="store scope"):
        make_assignment(member, make_store(org), "OWNER").full_clean()


def test_revocation_timestamp_matches_status() -> None:
    member = make_member(make_org(), User.objects.create_user("staff@example.com"))
    member.status = "revoked"
    with pytest.raises(IntegrityError), transaction.atomic():
        member.save()
    member.revoked_at = timezone.now()
    member.full_clean()
    member.save()
    assert member.revoked_at is not None
