from decimal import Decimal

from modules.catalog.models import Category, Product, ProductVariant, UnitOfMeasure
from modules.organizations.models import Organization
from tests.organization_fixtures import make_org


def make_catalog(slug: str = "catalog-business"):
    org = make_org(slug)
    category = Category.objects.create(
        organization=org, name="Hardware", slug="hardware"
    )
    unit = UnitOfMeasure.objects.create(
        organization=org, code="PCS", name="Piece", dimension="count"
    )
    product = Product.objects.create(
        organization=org, category=category, name="Bolt", code="BOLT"
    )
    variant = ProductVariant.objects.create(
        organization=org,
        product=product,
        sku="BOLT-01",
        base_unit=unit,
        selling_price=Decimal("2.50"),
        is_default=True,
    )
    return org, category, unit, product, variant


def make_variant(org: Organization, product: Product, unit: UnitOfMeasure, sku: str):
    return ProductVariant.objects.create(
        organization=org, product=product, base_unit=unit, sku=sku
    )
