from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.sales.models import ReturnStockAllocation
from tests.inventory_fixtures import make_location
from tests.sales_fixtures import make_allocation, make_return, make_sale

pytestmark = pytest.mark.django_db


def test_partial_return_and_original_allocation():
    data = make_sale()
    org, store, location, variant, *_ = data
    original = make_allocation(data)
    original.save()
    ret, line = make_return(data)
    allocation = ReturnStockAllocation(
        organization=org,
        store=store,
        sale_return=ret,
        return_line=line,
        original_sale_line=data[-1],
        original_stock_allocation=original,
        variant=variant,
        destination_location=location,
        quantity=Decimal(2),
        disposition="restock",
        unit_cost_snapshot=Decimal(4),
    )
    allocation.full_clean()
    allocation.save()
    allocation.quantity = Decimal(3)
    with pytest.raises(ValidationError, match="exceeds return line"):
        allocation.full_clean()
    allocation.quantity = Decimal(2)
    allocation.disposition = "quarantine"
    with pytest.raises(ValidationError, match="quarantine location"):
        allocation.full_clean()
    allocation.destination_location = make_location(
        org, store, location_type="quarantine", is_sellable=False
    )
    allocation.full_clean()


def test_return_quantity_limit():
    _, line = make_return(make_sale())
    line.return_quantity = Decimal(11)
    with pytest.raises(ValidationError, match="exceeds original"):
        line.full_clean()
    line.return_quantity = Decimal(0)
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()


def test_posted_return_requires_approval_and_credit_note():
    data = make_sale()
    ret, _ = make_return(data)
    ret.status = "posted"
    with pytest.raises(IntegrityError), transaction.atomic():
        ret.save()
    ret.approved_by = data[4]
    ret.approved_at = timezone.now()
    ret.posted_at = timezone.now()
    ret.credit_note_number = "CR-001"
    ret.full_clean()
    ret.save()
