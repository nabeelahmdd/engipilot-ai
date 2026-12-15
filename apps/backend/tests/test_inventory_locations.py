import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from tests.inventory_fixtures import make_inventory, make_location
from tests.organization_fixtures import make_store

pytestmark = pytest.mark.django_db


def test_location_hierarchy_and_store_codes():
    org, store, root, _ = make_inventory()
    child = make_location(org, store, "SHELF", parent=root)
    child.full_clean()
    other = make_store(org, "OTHER")
    make_location(org, other, "MAIN")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_location(org, store, "MAIN")
    root.parent = child
    with pytest.raises(ValidationError, match="hierarchy"):
        root.full_clean()


def test_one_default_location():
    org, store, _, _ = make_inventory()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_location(org, store, is_default=True)


@pytest.mark.parametrize("kind", ["quarantine", "damaged", "transit"])
def test_restricted_location_not_sellable(kind):
    org, store, _, _ = make_inventory()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_location(org, store, location_type=kind, is_sellable=True)
    location = make_location(org, store, location_type=kind, is_sellable=False)
    location.full_clean()


def test_cross_store_parent_rejected():
    org, _, location, _ = make_inventory()
    second = make_store(org, "OTHER")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_location(org, second, parent=location)
