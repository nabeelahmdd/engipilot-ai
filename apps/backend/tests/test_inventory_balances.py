from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from tests.inventory_fixtures import make_balance, make_inventory

pytestmark = pytest.mark.django_db


def test_available_quantity_and_unique_bucket():
    org, store, location, variant = make_inventory()
    balance = make_balance(
        org, store, location, variant, on_hand=Decimal(10), reserved=Decimal(3)
    )
    balance.full_clean()
    balance.save()
    assert balance.available_quantity == Decimal(7)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_balance(org, store, location, variant).save()


@pytest.mark.parametrize(
    "values",
    [
        {"on_hand": -1},
        {"reserved": -1},
        {"on_hand": 1, "reserved": 2},
        {"average_unit_cost": -1},
    ],
)
def test_invalid_balance_database_constraints(values):
    org, store, location, variant = make_inventory()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_balance(org, store, location, variant, **values).save()


def test_fractional_stock_and_precision():
    org, store, location, variant = make_inventory()
    unit = variant.base_unit
    unit.dimension = "mass"
    unit.decimal_precision = 3
    unit.save()
    variant.quantity_precision = 3
    variant.save()
    balance = make_balance(org, store, location, variant, on_hand=Decimal("1.125"))
    balance.full_clean()
    balance.save()
    balance.on_hand = Decimal("1.1251")
    with pytest.raises(ValidationError, match="precision"):
        balance.full_clean()


def test_non_stock_sku_rejected_by_validation():
    org, store, location, variant = make_inventory(mode="none")
    with pytest.raises(ValidationError, match="Non-stock"):
        make_balance(org, store, location, variant).full_clean()
