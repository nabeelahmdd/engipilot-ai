from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from modules.catalog.models import ProductIdentifier, ProductPackaging
from tests.catalog_fixtures import make_catalog, make_variant

pytestmark = pytest.mark.django_db


def test_gtin_aliases_share_scanner_namespace() -> None:
    org, _, unit, product, variant = make_catalog()
    barcode = ProductIdentifier.objects.create(
        organization=org, variant=variant, identifier_type="upc", value="036000291452"
    )
    assert barcode.value == "036000291452"
    assert barcode.normalized_value == "00036000291452"
    other = make_variant(org, product, unit, "OTHER")
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductIdentifier.objects.create(
            organization=org,
            variant=other,
            identifier_type="ean13",
            value="0036000291452",
        )


def test_invalid_gtin_check_digit() -> None:
    org, _, _, _, variant = make_catalog()
    with pytest.raises(ValidationError, match="check digit"):
        ProductIdentifier.objects.create(
            organization=org,
            variant=variant,
            identifier_type="upc",
            value="036000291451",
        )


def test_packaging_barcode() -> None:
    org, _, _, _, variant = make_catalog()
    package = ProductPackaging.objects.create(
        organization=org,
        variant=variant,
        name="Box",
        code="BOX",
        conversion_factor=Decimal(24),
    )
    identifier = ProductIdentifier.objects.create(
        organization=org,
        variant=variant,
        packaging=package,
        identifier_type="internal",
        value="box-bolt",
    )
    identifier.full_clean()
    assert identifier.normalized_value == "BOX-BOLT"
    assert identifier.packaging == package


def test_contextual_part_numbers() -> None:
    org, _, _, _, variant = make_catalog()
    for namespace in ("brand-a", "brand-b"):
        ProductIdentifier.objects.create(
            organization=org,
            variant=variant,
            identifier_type="manufacturer_part",
            namespace=namespace,
            value="BP-01",
        )
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductIdentifier.objects.create(
            organization=org,
            variant=variant,
            identifier_type="manufacturer_part",
            value="BP-02",
        )


def test_barcode_reusable_across_tenants() -> None:
    for slug in ("first", "second"):
        org, _, _, _, variant = make_catalog(slug)
        ProductIdentifier.objects.create(
            organization=org,
            variant=variant,
            identifier_type="internal",
            value="SAME-001",
        )


def test_new_identifier_full_clean_derives_normalized_value() -> None:
    org, _, _, _, variant = make_catalog()
    identifier = ProductIdentifier(
        organization=org, variant=variant, identifier_type="upc", value="036000291452"
    )
    identifier.full_clean()
    assert identifier.normalized_value == "00036000291452"
    identifier.save()
