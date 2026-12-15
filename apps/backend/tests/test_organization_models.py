import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from modules.accounts.models import User
from modules.organizations.models import Organization
from tests.organization_fixtures import make_member, make_org, make_store

pytestmark = pytest.mark.django_db


def test_organization_fields_and_audit() -> None:
    user = User.objects.create_user("owner@example.com")
    org = make_org()
    org.created_by = user
    org.save()
    org.full_clean()
    assert org.uuid
    assert org.created_by == user
    assert org.status == "active"
    assert org.archived_at is None


def test_duplicate_slug_rejected_by_database() -> None:
    make_org()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_org()


def test_noncanonical_slug_rejected_by_database() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        make_org("UPPERCASE")


@pytest.mark.parametrize(
    ("field", "value"),
    [("country_code", "IND"), ("currency_code", "inr"), ("timezone", "No/SuchZone")],
)
def test_invalid_organization_configuration(field: str, value: str) -> None:
    org = make_org()
    setattr(org, field, value)
    with pytest.raises(ValidationError) as exc:
        org.full_clean()
    assert field in exc.value.message_dict


def test_one_user_can_own_multiple_organizations() -> None:
    owner = User.objects.create_user("owner@example.com")
    first = make_member(make_org("first"), owner, "OWNER")
    second = make_member(make_org("second"), owner, "OWNER")
    first.full_clean()
    second.full_clean()
    assert owner.organization_memberships.count() == 2


def test_parent_organization_is_protected() -> None:
    org = make_org()
    make_store(org)
    with pytest.raises(ProtectedError):
        org.delete()
    assert Organization.objects.filter(pk=org.pk).exists()
