from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.catalog.models import (
    AttributeDefinition,
    AttributeOption,
    CategoryAttribute,
    ProductAttributeValue,
    VariantAttributeValue,
)
from tests.catalog_fixtures import make_catalog

pytestmark = pytest.mark.django_db


def test_decimal_product_attribute() -> None:
    org, category, _, product, _ = make_catalog()
    attribute = AttributeDefinition.objects.create(
        organization=org, code="DIAMETER", name="Diameter", data_type="decimal"
    )
    CategoryAttribute.objects.create(
        organization=org, category=category, attribute=attribute, is_filterable=True
    )
    value = ProductAttributeValue(
        organization=org,
        product=product,
        attribute=attribute,
        decimal_value=Decimal("2.5"),
    )
    value.full_clean()
    value.save()
    assert ProductAttributeValue.objects.filter(decimal_value__gt=2).count() == 1


def test_boolean_false_is_valid() -> None:
    org, category, _, product, _ = make_catalog()
    attr = AttributeDefinition.objects.create(
        organization=org, code="WATERPROOF", name="Waterproof", data_type="boolean"
    )
    CategoryAttribute.objects.create(
        organization=org, category=category, attribute=attr
    )
    value = ProductAttributeValue(
        organization=org, product=product, attribute=attr, boolean_value=False
    )
    value.full_clean()
    value.save()


def test_choice_variant_axis() -> None:
    org, category, _, _, variant = make_catalog()
    attr = AttributeDefinition.objects.create(
        organization=org, code="COLOR", name="Color", data_type="choice"
    )
    option = AttributeOption.objects.create(
        organization=org, attribute=attr, code="RED", label="Red"
    )
    CategoryAttribute.objects.create(
        organization=org, category=category, attribute=attr, is_variant_axis=True
    )
    value = VariantAttributeValue(
        organization=org, variant=variant, attribute=attr, option=option
    )
    value.full_clean()
    value.save()


@pytest.mark.parametrize("mode", ["missing", "multiple", "wrong_type"])
def test_invalid_typed_value(mode: str) -> None:
    org, category, _, product, _ = make_catalog()
    attr = AttributeDefinition.objects.create(
        organization=org, code="LENGTH", name="Length", data_type="decimal"
    )
    CategoryAttribute.objects.create(
        organization=org, category=category, attribute=attr
    )
    value = ProductAttributeValue(organization=org, product=product, attribute=attr)
    if mode in {"multiple", "wrong_type"}:
        value.text_value = "incorrect"
    if mode == "multiple":
        value.decimal_value = Decimal(1)
    with pytest.raises(ValidationError):
        value.full_clean()
    if mode != "wrong_type":
        with pytest.raises(IntegrityError), transaction.atomic():
            value.save()


def test_attribute_must_be_configured() -> None:
    org, _, _, product, _ = make_catalog()
    attr = AttributeDefinition.objects.create(
        organization=org, code="LENGTH", name="Length", data_type="integer"
    )
    value = ProductAttributeValue(
        organization=org, product=product, attribute=attr, integer_value=3
    )
    with pytest.raises(ValidationError, match="not configured"):
        value.full_clean()
