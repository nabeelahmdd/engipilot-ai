from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from tests.inventory_fixtures import make_lot, make_serial
from tests.sales_fixtures import make_allocation, make_sale

pytestmark = pytest.mark.django_db


def test_multiple_lot_allocations():
    data = make_sale(mode="lot")
    org, _, _, variant, *_ = data
    for number in ("LOT-001", "LOT-002"):
        lot = make_lot(org, variant, number)
        allocation = make_allocation(
            data, lot=lot, quantity=Decimal(5), cost_total=Decimal(20)
        )
        allocation.full_clean()
        allocation.save()
    assert data[-1].stock_allocations.count() == 2


def test_serial_allocation_is_one_and_unique_in_sale():
    data = make_sale(mode="serial")
    org, _, location, variant, *_ = data
    serial = make_serial(org, variant, location)
    allocation = make_allocation(data, serial_item=serial, quantity=Decimal(1))
    allocation.full_clean()
    allocation.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_allocation(data, serial_item=serial, quantity=Decimal(1)).save()
    allocation.quantity = Decimal(2)
    with pytest.raises(IntegrityError), transaction.atomic():
        allocation.save()


def test_nonstock_and_missing_lot_rejected():
    data = make_sale(mode="lot")
    with pytest.raises(ValidationError, match="tracking mode"):
        make_allocation(data).full_clean()
    variant = data[3]
    variant.tracking_mode = "none"
    variant.save()
    with pytest.raises(ValidationError, match="Non-stock"):
        make_allocation(data).full_clean()


def test_single_allocation_cannot_exceed_line():
    data = make_sale()
    with pytest.raises(ValidationError, match="exceeds sale line"):
        make_allocation(data, quantity=Decimal(11)).full_clean()
