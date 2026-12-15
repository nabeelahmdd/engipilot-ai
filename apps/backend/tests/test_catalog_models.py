import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from modules.catalog.models import Brand, Category, Product, ProductVariant
from tests.catalog_fixtures import make_catalog, make_variant

pytestmark = pytest.mark.django_db


def test_catalog_and_product_activation() -> None:
    org, category, _, product, variant = make_catalog()
    assert product.status == "draft"
    product.status = "active"
    product.full_clean()
    product.save()
    assert variant.organization == org
    missing = Product(
        organization=org, category=category, name="New", code="NEW", status="active"
    )
    with pytest.raises(ValidationError, match="active default SKU"):
        missing.full_clean()


def test_category_root_and_sibling_uniqueness() -> None:
    org, category, _, _, _ = make_catalog()
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(organization=org, name="Other", slug=category.slug)
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(organization=org, name="HARDWARE", slug="other")
    child = Category.objects.create(
        organization=org, parent=category, name="Hardware", slug=category.slug
    )
    category.parent = child
    with pytest.raises(ValidationError, match="hierarchy"):
        category.full_clean()


def test_tenant_scoped_brand_and_sku() -> None:
    first, _, unit, product, variant = make_catalog("first")
    second, _, _, _, other_variant = make_catalog("second")
    assert variant.sku == other_variant.sku
    Brand.objects.create(organization=first, name="Brand", slug="brand")
    Brand.objects.create(organization=second, name="Brand", slug="brand")
    with pytest.raises(IntegrityError), transaction.atomic():
        Brand.objects.create(organization=first, name="Other", slug="brand")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_variant(first, product, unit, variant.sku)


def test_at_most_one_default_variant() -> None:
    org, _, unit, product, _ = make_catalog()
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductVariant.objects.create(
            organization=org,
            product=product,
            sku="OTHER",
            base_unit=unit,
            is_default=True,
        )


def test_protected_product_relationship() -> None:
    _, _, _, product, _ = make_catalog()
    with pytest.raises(ProtectedError):
        product.delete()
