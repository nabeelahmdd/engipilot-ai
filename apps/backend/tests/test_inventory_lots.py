from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from tests.inventory_fixtures import (
    make_balance,
    make_inventory,
    make_location,
    make_lot,
)
from tests.organization_fixtures import make_store

pytestmark = pytest.mark.django_db


def test_lot_is_shared_across_stores():
    org, store, location, variant = make_inventory(mode="lot")
    lot = make_lot(org, variant, expires_on=date(2030, 1, 1))
    lot.full_clean()
    second = make_store(org, "OTHER")
    other_location = make_location(org, second)
    for current_store, current_location in [
        (store, location),
        (second, other_location),
    ]:
        balance = make_balance(
            org, current_store, current_location, variant, lot=lot, on_hand=Decimal(5)
        )
        balance.full_clean()
        balance.save()
    assert lot.inventory_balances.count() == 2


def test_lot_date_order_and_unique_identifier():
    org, _, _, variant = make_inventory(mode="lot")
    make_lot(org, variant)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_lot(org, variant)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_lot(
            org,
            variant,
            "BAD",
            manufactured_on=date(2030, 1, 1),
            expires_on=date(2029, 1, 1),
        )


def test_lot_tracking_required():
    org, store, location, variant = make_inventory(mode="lot")
    with pytest.raises(ValidationError, match="tracking mode"):
        make_balance(org, store, location, variant).full_clean()


def test_quantity_sku_cannot_use_lot():
    org, store, location, variant = make_inventory()
    lot = make_lot(org, variant)
    with pytest.raises(ValidationError, match="Lot tracking"):
        lot.full_clean()
    with pytest.raises(ValidationError, match="tracking mode"):
        make_balance(org, store, location, variant, lot=lot).full_clean()
