from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.inventory.models import StockCount, StockCountLine
from tests.inventory_fixtures import make_inventory

pytestmark = pytest.mark.django_db


def test_count_variance_and_snapshot():
    org, store, location, variant = make_inventory()
    count = StockCount.objects.create(
        organization=org, store=store, reference_number="COUNT-1"
    )
    line = StockCountLine(
        organization=org,
        store=store,
        count=count,
        location=location,
        variant=variant,
        expected_quantity=Decimal(120),
    )
    line.full_clean()
    line.save()
    assert line.variance is None
    line.counted_quantity = Decimal(115)
    line.counted_at = timezone.now()
    line.full_clean()
    line.save()
    assert line.variance == Decimal(-5)
    assert count.adjustment_id is None
    with pytest.raises(IntegrityError), transaction.atomic():
        StockCountLine.objects.create(
            organization=org,
            store=store,
            count=count,
            location=location,
            variant=variant,
            expected_quantity=120,
        )


def test_count_timestamp_and_state_constraints():
    org, store, location, variant = make_inventory()
    count = StockCount.objects.create(
        organization=org, store=store, reference_number="COUNT-1"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        StockCountLine.objects.create(
            organization=org,
            store=store,
            count=count,
            location=location,
            variant=variant,
            expected_quantity=10,
            counted_quantity=9,
        )
    count.status = "completed"
    with pytest.raises(IntegrityError), transaction.atomic():
        count.save()
