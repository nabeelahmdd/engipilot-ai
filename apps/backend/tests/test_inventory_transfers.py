from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.accounts.models import User
from modules.inventory.models import StockTransfer, StockTransferLine
from tests.inventory_fixtures import make_inventory, make_location, make_serial
from tests.organization_fixtures import make_store

pytestmark = pytest.mark.django_db


def make_transfer(mode="quantity"):
    org, store, source, variant = make_inventory(mode=mode)
    destination = make_location(org, make_store(org, "OTHER"))
    transit = make_location(
        org, store, "TRANSIT", location_type="transit", is_sellable=False
    )
    transfer = StockTransfer.objects.create(
        organization=org,
        source_location=source,
        destination_location=destination,
        transit_location=transit,
        reference_number="TR-1",
    )
    return transfer, variant


def test_transfer_lifecycle_schema():
    transfer, variant = make_transfer()
    line = StockTransferLine.objects.create(
        organization=transfer.organization,
        transfer=transfer,
        variant=variant,
        quantity=Decimal(3),
    )
    transfer.full_clean()
    transfer.status = "dispatched"
    with pytest.raises(IntegrityError), transaction.atomic():
        transfer.save()
    transfer.dispatched_by = User.objects.create_user("dispatcher@example.com")
    transfer.dispatched_at = timezone.now()
    transfer.full_clean()
    transfer.save()
    line.refresh_from_db()
    with pytest.raises(ValidationError, match="Dispatch cost"):
        line.full_clean()
    line.dispatched_unit_cost = Decimal("2.50")
    line.full_clean()
    line.save()
    transfer.status = "received"
    transfer.received_at = timezone.now()
    transfer.received_by = transfer.dispatched_by
    transfer.full_clean()
    transfer.save()


def test_transfer_endpoints_distinct_and_transit_type():
    transfer, _ = make_transfer()
    transfer.transit_location = transfer.destination_location
    with pytest.raises(ValidationError, match="transit location"):
        transfer.full_clean()
    transfer.destination_location = transfer.source_location
    with pytest.raises(IntegrityError), transaction.atomic():
        transfer.save()


def test_serial_cannot_appear_twice_on_transfer():
    transfer, variant = make_transfer(mode="serial")
    serial = make_serial(transfer.organization, variant, transfer.source_location)
    fields = dict(
        organization=transfer.organization,
        transfer=transfer,
        variant=variant,
        serial_item=serial,
        quantity=1,
    )
    StockTransferLine.objects.create(**fields)
    with pytest.raises(IntegrityError), transaction.atomic():
        StockTransferLine.objects.create(**fields)
