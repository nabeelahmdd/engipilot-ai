from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.purchases.models import Supplier, SupplierProduct
from tests.purchase_fixtures import make_purchase

pytestmark = pytest.mark.django_db


def test_supplier_and_purchase_order():
    org, _, _, variant, _, supplier, order, line = make_purchase()
    supplier.full_clean()
    order.full_clean()
    line.full_clean()
    product = SupplierProduct.objects.create(
        organization=org,
        supplier=supplier,
        variant=variant,
        supplier_product_code="SUP-01",
        currency_code="INR",
    )
    product.full_clean()
    assert order.lines.count() == 1
    with pytest.raises(IntegrityError), transaction.atomic():
        Supplier.objects.create(
            organization=org,
            name="Duplicate",
            code=supplier.code,
            country_code="IN",
            currency_code="INR",
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("base_quantity", Decimal("99")),
        ("ordered_quantity", Decimal("0")),
        ("unit_price", Decimal("-1")),
        ("conversion_factor", Decimal("0")),
        ("tax_rate", Decimal("101")),
    ],
)
def test_order_line_constraints(field, value):
    *_, line = make_purchase()
    setattr(line, field, value)
    with pytest.raises(IntegrityError), transaction.atomic():
        line.save()


def test_approval_and_totals():
    *_, order, _ = make_purchase()
    order.status = "approved"
    with pytest.raises(IntegrityError), transaction.atomic():
        order.save()
    order.status = "draft"
    order.grand_total = Decimal(100)
    with pytest.raises(IntegrityError), transaction.atomic():
        order.save()


def test_conversion_validation():
    *_, line = make_purchase()
    line.base_quantity = Decimal("99")
    with pytest.raises(ValidationError):
        line.full_clean()
