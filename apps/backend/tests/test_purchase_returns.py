from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.purchases.models import PurchaseReturnLine
from tests.purchase_fixtures import make_purchase, make_receipt, make_return

pytestmark = pytest.mark.django_db


def make_return_line(data, receipt, item, ret):
    org, store, location, variant, *_ = data
    return PurchaseReturnLine(
        organization=org,
        store=store,
        goods_receipt=receipt,
        purchase_return=ret,
        receipt_line=item,
        variant=variant,
        location=location,
        return_quantity=Decimal(5),
        unit_cost=Decimal(11),
    )


def test_return_quantity_and_original_receipt():
    data = make_purchase()
    receipt, item = make_receipt(data)
    ret = make_return(data, receipt)
    line = make_return_line(data, receipt, item, ret)
    line.full_clean()
    line.save()
    line.return_quantity = Decimal(51)
    with pytest.raises(ValidationError, match="exceeds accepted"):
        line.full_clean()
    line.return_quantity = Decimal(0)
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()


def test_return_cannot_reference_other_receipt():
    data = make_purchase()
    first, item = make_receipt(data)
    second, other_item = make_receipt(data, "GRN-002")
    ret = make_return(data, first)
    line = make_return_line(data, first, item, ret)
    line.receipt_line = other_item
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()
    line.receipt_line = item
    line.goods_receipt = second
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()
