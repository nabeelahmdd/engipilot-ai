from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.sales.models import SaleRefund
from tests.sales_fixtures import make_payment, make_return, make_sale

pytestmark = pytest.mark.django_db


def make_refund(data, ret, payment):
    org, store, _, _, actor, _, _, session, sale, _ = data
    return SaleRefund(
        organization=org,
        store=store,
        sale_return=ret,
        original_sale=sale,
        original_payment=payment,
        pos_session=session,
        reference_number="REF-001",
        refund_method="cash",
        amount=Decimal(20),
        currency_code="INR",
        processed_by=actor,
    )


def test_refund_amount_and_post_state():
    data = make_sale()
    ret, _ = make_return(data)
    payment = make_payment(data)
    payment.save()
    refund = make_refund(data, ret, payment)
    refund.full_clean()
    refund.save()
    refund.amount = Decimal(21)
    with pytest.raises(ValidationError, match="exceeds return"):
        refund.full_clean()
    refund.amount = Decimal(20)
    refund.status = "posted"
    with pytest.raises(IntegrityError), transaction.atomic():
        refund.save()
    refund.refunded_at = timezone.now()
    refund.full_clean()
    refund.save()


def test_refund_must_reference_original_sale_payment():
    data = make_sale("first")
    other = make_sale("second")
    ret, _ = make_return(data)
    payment = make_payment(other)
    payment.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_refund(data, ret, payment).save()
