from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from modules.catalog.models import ProductImage, StoreAssortment
from modules.organizations.models import RolePermission
from tests.catalog_fixtures import make_catalog
from tests.organization_fixtures import make_store

pytestmark = pytest.mark.django_db


def test_store_specific_price() -> None:
    org, _, _, _, variant = make_catalog()
    first = StoreAssortment.objects.create(
        organization=org, store=make_store(org), variant=variant
    )
    second = StoreAssortment.objects.create(
        organization=org,
        store=make_store(org, "SECOND"),
        variant=variant,
        selling_price_override=Decimal("5.00"),
    )
    assert first.selling_price_override is None
    assert second.selling_price_override == Decimal("5.00")
    with pytest.raises(IntegrityError), transaction.atomic():
        StoreAssortment.objects.create(
            organization=org, store=first.store, variant=variant
        )


def test_primary_product_image_unique() -> None:
    org, _, _, product, _ = make_catalog()
    ProductImage.objects.create(
        organization=org,
        product=product,
        storage_key="catalog/first.png",
        is_primary=True,
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductImage.objects.create(
            organization=org,
            product=product,
            storage_key="catalog/second.png",
            is_primary=True,
        )


def test_catalog_roles_are_least_privilege() -> None:
    assert RolePermission.objects.filter(
        role__code="OWNER", permission__code="catalog.create"
    ).exists()
    assert RolePermission.objects.filter(
        role__code="STORE_MANAGER", permission__code="assortment.manage"
    ).exists()
    assert not RolePermission.objects.filter(
        role__scope="store",
        permission__code__in=["catalog.create", "catalog.update", "pricing.manage"],
    ).exists()
    migration = import_module(
        "modules.catalog.migrations.0003_seed_catalog_permissions"
    )
    count = RolePermission.objects.count()
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_permissions(apps, editor)
        migration.seed_permissions(apps, editor)
    assert RolePermission.objects.count() == count
