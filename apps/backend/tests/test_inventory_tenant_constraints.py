from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from modules.inventory.models import StockTransfer
from modules.organizations.models import RolePermission
from tests.catalog_fixtures import make_variant
from tests.inventory_fixtures import (
    make_balance,
    make_inventory,
    make_lot,
    make_movement,
    make_serial,
)
from tests.organization_fixtures import make_store

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("relation", ["store", "location", "variant"])
def test_cross_tenant_balance_bulk_create(relation):
    org, store, location, variant = make_inventory("first")
    _, second_store, second_location, second_variant = make_inventory("second")
    balance = make_balance(org, store, location, variant)
    setattr(
        balance,
        relation,
        {"store": second_store, "location": second_location, "variant": second_variant}[
            relation
        ],
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        type(balance).objects.bulk_create([balance])


def test_same_tenant_wrong_store_location_rejected():
    org, _, location, variant = make_inventory()
    other = make_store(org, "OTHER")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_balance(org, other, location, variant).save()


def test_lot_must_belong_to_same_variant():
    org, store, location, variant = make_inventory(mode="lot")
    other = make_variant(org, variant.product, variant.base_unit, "OTHER")
    lot = make_lot(org, other)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_balance(org, store, location, variant, lot=lot).save()


def test_serial_must_belong_to_same_variant():
    org, store, location, variant = make_inventory(mode="serial")
    other = make_variant(org, variant.product, variant.base_unit, "OTHER")
    serial = make_serial(org, other, location)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_movement(
            org, store, location, variant, serial_item=serial, quantity_delta=1
        ).save()


def test_cross_tenant_transfer_rejected():
    org, _, location, _ = make_inventory("first")
    _, _, other, _ = make_inventory("second")
    with pytest.raises(IntegrityError), transaction.atomic():
        StockTransfer.objects.create(
            organization=org,
            source_location=location,
            destination_location=other,
            reference_number="TR-1",
        )


def test_inventory_roles_and_seed_idempotency():
    assert RolePermission.objects.filter(
        role__code="OWNER", permission__code="inventory.cost_read"
    ).exists()
    assert RolePermission.objects.filter(
        role__code="INVENTORY_CLERK", permission__code="inventory.receive"
    ).exists()
    assert not RolePermission.objects.filter(
        role__scope="store", permission__code="inventory.cost_read"
    ).exists()
    assert not RolePermission.objects.filter(
        role__code="CASHIER", permission__code="inventory.adjust"
    ).exists()
    migration = import_module(
        "modules.inventory.migrations.0003_seed_inventory_permissions"
    )
    count = RolePermission.objects.count()
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_permissions(apps, editor)
        migration.seed_permissions(apps, editor)
    assert RolePermission.objects.count() == count
