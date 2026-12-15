from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.sales.models import Customer
from tests.sales_fixtures import make_sale

pytestmark = pytest.mark.django_db


def test_customer_code_is_tenant_scoped():
    first = make_sale("first")
    second = make_sale("second")
    assert first[5].code == second[5].code
    with pytest.raises(IntegrityError), transaction.atomic():
        Customer.objects.create(
            organization=first[0],
            code=first[5].code,
            name="Duplicate",
            country_code="IN",
        )


def test_credit_disabled_limit_and_walk_in_credit():
    *_, customer, _, _, sale, _ = make_sale()
    customer.credit_limit = Decimal(100)
    with pytest.raises(IntegrityError), transaction.atomic():
        customer.save()
    sale.customer = None
    sale.due_date = timezone.localdate()
    with pytest.raises(IntegrityError), transaction.atomic():
        sale.save()


def test_credit_requires_authorized_customer():
    *_, customer, _, _, sale, _ = make_sale()
    sale.due_date = timezone.localdate()
    with pytest.raises(ValidationError, match="authorized customer"):
        sale.full_clean()
    customer.credit_enabled = True
    customer.credit_limit = Decimal(100)
    customer.save()
    sale.full_clean()
