from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.catalog.models import ProductPackaging
from tests.catalog_fixtures import make_catalog

pytestmark = pytest.mark.django_db


def test_decimal_packaging_conversion() -> None:
    org, _, _, _, variant = make_catalog()
    package = ProductPackaging(
        organization=org,
        variant=variant,
        name="Box",
        code="BOX",
        conversion_factor=Decimal("24"),
    )
    package.full_clean()
    package.save()
    assert package.conversion_factor * 10 == Decimal("240")
    package.conversion_factor = Decimal("0.5")
    with pytest.raises(ValidationError, match="precision"):
        package.full_clean()


@pytest.mark.parametrize("factor", ["0", "-1"])
def test_invalid_conversion_rejected_by_database(factor: str) -> None:
    org, _, _, _, variant = make_catalog()
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductPackaging.objects.create(
            organization=org,
            variant=variant,
            name="Box",
            code="BOX",
            conversion_factor=Decimal(factor),
        )


def test_serial_quantities_are_whole_units() -> None:
    _, _, unit, _, variant = make_catalog()
    unit.decimal_precision = 3
    unit.save()
    variant.tracking_mode = "serial"
    variant.quantity_precision = 1
    with pytest.raises(IntegrityError), transaction.atomic():
        variant.save()
    variant.quantity_precision = 0
    variant.full_clean()
    variant.save()


def test_service_tracking_policy() -> None:
    _, _, _, product, variant = make_catalog()
    product.product_type = "service"
    product.save()
    variant.refresh_from_db()
    with pytest.raises(ValidationError, match="product type"):
        variant.full_clean()
    variant.tracking_mode = "none"
    variant.full_clean()


def test_fractional_quantities() -> None:
    _, _, unit, _, variant = make_catalog()
    unit.dimension = "mass"
    unit.decimal_precision = 3
    unit.save()
    variant.quantity_precision = 3
    variant.refresh_from_db()
    variant.quantity_precision = 3
    variant.full_clean()
    variant.save()


def test_negative_price_rejected() -> None:
    _, _, _, _, variant = make_catalog()
    variant.selling_price = Decimal("-1")
    with pytest.raises(IntegrityError), transaction.atomic():
        variant.save()
