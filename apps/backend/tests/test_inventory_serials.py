from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.catalog.models import UnitOfMeasure
from tests.inventory_fixtures import make_inventory, make_location, make_serial

pytestmark = pytest.mark.django_db


def test_serial_and_imei_uniqueness():
    org, _, location, variant = make_inventory(mode="serial")
    item = make_serial(org, variant, location, imei="123456789012345")
    item.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_serial(org, variant, location)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_serial(org, variant, location, "OTHER", imei=item.imei)


def test_serial_location_state():
    org, _, location, variant = make_inventory(mode="serial")
    item = make_serial(org, variant, location)
    item.status = "sold"
    with pytest.raises(IntegrityError), transaction.atomic():
        item.save()
    item.current_location = None
    item.full_clean()
    item.save()


def test_unique_item_weight():
    org, _, location, variant = make_inventory(mode="serial")
    gram = UnitOfMeasure.objects.create(
        organization=org, code="G", name="Gram", dimension="mass", decimal_precision=3
    )
    item = make_serial(
        org, variant, location, measured_weight=Decimal("8.45"), weight_unit=gram
    )
    item.full_clean()
    item.weight_unit = variant.base_unit
    with pytest.raises(ValidationError, match="mass"):
        item.full_clean()


def test_serial_transit_location_validation():
    org, store, location, variant = make_inventory(mode="serial")
    item = make_serial(org, variant, location)
    item.status = "in_transit"
    with pytest.raises(ValidationError, match="Transit"):
        item.full_clean()
    item.current_location = make_location(
        org, store, location_type="transit", is_sellable=False
    )
    item.full_clean()
