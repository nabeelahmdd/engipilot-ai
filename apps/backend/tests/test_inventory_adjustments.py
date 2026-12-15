from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.accounts.models import User
from modules.inventory.models import StockAdjustment, StockAdjustmentLine, StockMovement
from tests.inventory_fixtures import make_inventory

pytestmark = pytest.mark.django_db


def test_draft_adjustment_does_not_post_stock():
    org, store, location, variant = make_inventory()
    adjustment = StockAdjustment.objects.create(
        organization=org, store=store, reference_number="ADJ-1", reason_type="opening"
    )
    line = StockAdjustmentLine(
        organization=org,
        store=store,
        adjustment=adjustment,
        location=location,
        variant=variant,
        quantity_delta=Decimal(5),
    )
    line.full_clean()
    line.save()
    assert adjustment.status == "draft"
    assert not StockMovement.objects.exists()
    adjustment.status = "posted"
    with pytest.raises(IntegrityError), transaction.atomic():
        adjustment.save()
    adjustment.approved_by = User.objects.create_user("owner@example.com")
    adjustment.posted_at = timezone.now()
    adjustment.full_clean()


def test_zero_adjustment_rejected():
    org, store, location, variant = make_inventory()
    adjustment = StockAdjustment.objects.create(
        organization=org,
        store=store,
        reference_number="ADJ-1",
        reason_type="correction",
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        StockAdjustmentLine.objects.create(
            organization=org,
            store=store,
            adjustment=adjustment,
            location=location,
            variant=variant,
            quantity_delta=0,
        )
