from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from modules.catalog.models import (
    AttributeDefinition,
    AttributeOption,
    Product,
    ProductAttributeValue,
    ProductIdentifier,
    ProductImage,
    ProductPackaging,
    StoreAssortment,
)
from tests.catalog_fixtures import make_catalog, make_variant
from tests.organization_fixtures import make_store

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("relation", ["category", "unit", "product", "store"])
def test_cross_tenant_relations_rejected(relation: str) -> None:
    org, _, unit, product, variant = make_catalog("first")
    other, other_category, other_unit, other_product, _ = make_catalog("second")
    with pytest.raises(IntegrityError), transaction.atomic():
        if relation == "category":
            Product.objects.create(
                organization=org, category=other_category, name="Bad", code="BAD"
            )
        elif relation == "unit":
            make_variant(org, product, other_unit, "BAD")
        elif relation == "product":
            make_variant(org, other_product, unit, "BAD")
        else:
            StoreAssortment.objects.create(
                organization=org, store=make_store(other), variant=variant
            )


def test_packaging_must_match_variant() -> None:
    org, _, unit, product, variant = make_catalog()
    other = make_variant(org, product, unit, "OTHER")
    package = ProductPackaging.objects.create(
        organization=org,
        variant=other,
        name="Box",
        code="BOX",
        conversion_factor=Decimal(10),
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductIdentifier.objects.create(
            organization=org,
            variant=variant,
            packaging=package,
            identifier_type="internal",
            value="WRONG",
        )


def test_image_must_match_product() -> None:
    org, category, unit, product, _ = make_catalog()
    second = Product.objects.create(
        organization=org, category=category, name="Other", code="OTHER"
    )
    variant = make_variant(org, second, unit, "OTHER")
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductImage.objects.create(
            organization=org, product=product, variant=variant, storage_key="bad.png"
        )


def test_option_must_match_attribute() -> None:
    org, _, _, product, _ = make_catalog()
    first = AttributeDefinition.objects.create(
        organization=org, code="COLOR", name="Color", data_type="choice"
    )
    second = AttributeDefinition.objects.create(
        organization=org, code="SIZE", name="Size", data_type="choice"
    )
    option = AttributeOption.objects.create(
        organization=org, attribute=second, code="L", label="Large"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductAttributeValue.objects.create(
            organization=org, product=product, attribute=first, option=option
        )
