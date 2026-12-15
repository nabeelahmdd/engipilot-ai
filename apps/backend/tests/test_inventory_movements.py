from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction

from modules.inventory.models import StockMovement
from tests.inventory_fixtures import make_inventory, make_movement, make_serial

pytestmark = pytest.mark.django_db


def test_movement_and_idempotent_line():
    org, store, location, variant = make_inventory()
    movement = make_movement(org, store, location, variant)
    movement.full_clean()
    movement.save()
    duplicate = make_movement(
        org, store, location, variant, operation_id=movement.operation_id
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        duplicate.save()


@pytest.mark.parametrize(
    "kind,quantity",
    [
        ("opening", "-1"),
        ("sale", "1"),
        ("receipt", "0"),
        ("disposal", "1"),
    ],
)
def test_movement_direction(kind, quantity):
    org, store, location, variant = make_inventory()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_movement(
            org,
            store,
            location,
            variant,
            movement_type=kind,
            quantity_delta=Decimal(quantity),
        ).save()


def test_ledger_rejects_update_delete_and_raw_sql():
    org, store, location, variant = make_inventory()
    movement = make_movement(org, store, location, variant)
    movement.save()
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        StockMovement.objects.filter(pk=movement.pk).update(reason="edited")
    with pytest.raises(IntegrityError, match="append-only"), transaction.atomic():
        movement.delete()
    with (
        pytest.raises(IntegrityError, match="append-only"),
        transaction.atomic(),
        connection.cursor() as cursor,
    ):
        cursor.execute(
            "UPDATE inventory_stockmovement SET reason = %s WHERE id = %s",
            ["changed", movement.pk],
        )
    movement.refresh_from_db()
    assert movement.reason == ""


def test_serial_movement_exactly_one():
    org, store, location, variant = make_inventory(mode="serial")
    item = make_serial(org, variant, location)
    move = make_movement(org, store, location, variant, serial_item=item)
    with pytest.raises(IntegrityError), transaction.atomic():
        move.save()
    move.quantity_delta = Decimal(1)
    move.full_clean()
    move.save()


def test_movement_tracking_and_currency_validation():
    org, store, location, variant = make_inventory(mode="lot")
    move = make_movement(org, store, location, variant)
    with pytest.raises(ValidationError, match="tracking mode"):
        move.full_clean()
    variant.tracking_mode = "quantity"
    variant.save()
    move.currency_code = "USD"
    with pytest.raises(ValidationError, match="organization currency"):
        move.full_clean()
