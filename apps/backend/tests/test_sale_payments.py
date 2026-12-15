from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from tests.sales_fixtures import make_payment, make_sale

pytestmark = pytest.mark.django_db


def test_split_payment_and_cash_change():
    data = make_sale()
    cash = make_payment(data)
    cash.full_clean()
    cash.save()
    upi = make_payment(
        data,
        "PAY-002",
        payment_method="upi",
        amount=Decimal(40),
        tendered_amount=None,
        change_amount=Decimal(0),
    )
    upi.full_clean()
    upi.save()
    assert data[-2].payments.count() == 2


@pytest.mark.parametrize(
    "field,value",
    [
        ("amount", Decimal(0)),
        ("change_amount", Decimal(-1)),
        ("tendered_amount", Decimal(99)),
        ("payment_method", "upi"),
        ("currency_code", "USD"),
    ],
)
def test_payment_constraints(field, value):
    payment = make_payment(make_sale())
    setattr(payment, field, value)
    with pytest.raises(IntegrityError), transaction.atomic():
        payment.save()


def test_posted_payment_time_and_idempotency():
    data = make_sale()
    payment = make_payment(data, status="posted")
    with pytest.raises(IntegrityError), transaction.atomic():
        payment.save()
    payment.paid_at = timezone.now()
    payment.full_clean()
    payment.save()
    other = make_payment(data, "PAY-002", operation_id=payment.operation_id)
    with pytest.raises(IntegrityError), transaction.atomic():
        other.save()
