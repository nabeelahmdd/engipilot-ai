from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.inventory.models import InventoryBalance, StockMovement
from tests.purchase_fixtures import make_purchase, make_receipt

pytestmark = pytest.mark.django_db


def test_partial_receipts_do_not_post_stock():
    data = make_purchase()
    receipt, line = make_receipt(data)
    second, second_line = make_receipt(data, "GRN-002")
    receipt.full_clean()
    line.full_clean()
    assert receipt.purchase_order_id == second.purchase_order_id
    assert line.accepted_quantity + second_line.accepted_quantity == 100
    assert not InventoryBalance.objects.filter(variant=line.variant).exists()
    assert not StockMovement.objects.filter(variant=line.variant).exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("received_quantity", Decimal(0)),
        ("accepted_quantity", Decimal(49)),
        ("rejected_quantity", Decimal(-1)),
        ("unit_cost", Decimal(-1)),
        ("landed_unit_cost", Decimal(9)),
    ],
)
def test_receipt_line_constraints(field, value):
    _, line = make_receipt(make_purchase())
    setattr(line, field, value)
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()


def test_receipt_post_state_and_operation():
    data = make_purchase()
    receipt, _ = make_receipt(data)
    second, _ = make_receipt(data, "GRN-002")
    second.operation_id = receipt.operation_id
    with pytest.raises(IntegrityError), transaction.atomic():
        second.save()
    receipt.status = "posted"
    with pytest.raises(IntegrityError), transaction.atomic():
        receipt.save()


def test_rejected_quantity_requires_reason():
    _, line = make_receipt(make_purchase())
    line.accepted_quantity = Decimal(49)
    line.rejected_quantity = Decimal(1)
    with pytest.raises(ValidationError, match="Rejection reason"):
        line.full_clean()


def test_lot_mode_requires_lot():
    _, line = make_receipt(make_purchase())
    line.variant.tracking_mode = "lot"
    line.variant.save()
    with pytest.raises(ValidationError, match="tracking mode"):
        line.full_clean()
