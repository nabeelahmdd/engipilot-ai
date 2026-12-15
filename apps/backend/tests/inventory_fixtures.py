from decimal import Decimal
from uuid import uuid4

from modules.accounts.models import User
from modules.inventory.models import (
    InventoryBalance,
    SerialItem,
    StockLocation,
    StockLot,
    StockMovement,
)
from tests.catalog_fixtures import make_catalog
from tests.organization_fixtures import make_store


def make_inventory(slug="inventory-business", mode="quantity"):
    org, _, unit, _, variant = make_catalog(slug)
    variant.tracking_mode = mode
    variant.save()
    store = make_store(org)
    location = StockLocation.objects.create(
        organization=org, store=store, name="Main", code="MAIN", is_default=True
    )
    return org, store, location, variant


def make_location(org, store, code="SECOND", **kwargs):
    return StockLocation.objects.create(
        organization=org, store=store, name=code, code=code, **kwargs
    )


def make_balance(org, store, location, variant, **kwargs):
    return InventoryBalance(
        organization=org, store=store, location=location, variant=variant, **kwargs
    )


def make_lot(org, variant, number="LOT-001", **kwargs):
    return StockLot.objects.create(
        organization=org, variant=variant, lot_number=number, **kwargs
    )


def make_serial(org, variant, location, number="SN-001", **kwargs):
    return SerialItem.objects.create(
        organization=org,
        variant=variant,
        current_location=location,
        serial_number=number,
        acquisition_cost=Decimal("125.50"),
        **kwargs,
    )


def make_movement(org, store, location, variant, **kwargs):
    fields = dict(
        organization=org,
        store=store,
        location=location,
        variant=variant,
        movement_type="opening",
        quantity_delta=Decimal("10"),
        unit_cost=Decimal("2.50"),
        currency_code=org.currency_code,
        base_unit=variant.base_unit,
        operation_id=uuid4(),
        line_number=1,
        source_type="adjustment",
    )
    fields.update(kwargs)
    if "performed_by" not in fields:
        fields["performed_by"] = User.objects.create_user(
            email=f"{uuid4().hex}@example.com"
        )
    return StockMovement(**fields)
