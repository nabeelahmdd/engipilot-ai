import pytest
from django.core.exceptions import ValidationError

from modules.imports.registry import IMPORT_REGISTRY, field_metadata, get_target

pytestmark = pytest.mark.django_db


def test_registered_fields_exist_and_match_metadata():
    assert len(IMPORT_REGISTRY) == 9
    for key, target in IMPORT_REGISTRY.items():
        assert set(target.matching_fields) <= target.fields
        assert target.required_on_create <= target.fields
        for name in target.fields:
            assert field_metadata(key, name)["data_type"]
        for name in target.matching_fields:
            assert not field_metadata(key, name)["allow_update"]


@pytest.mark.parametrize(
    "key",
    [
        "accounts.user",
        "inventory.inventorybalance",
        "inventory.stockmovement",
        "organizations.role",
        "billing.subscription",
        "sales.sale",
    ],
)
def test_registry_denies_unregistered_targets(key):
    with pytest.raises(ValidationError):
        get_target(key)


@pytest.mark.parametrize(
    "name", ["organization", "id", "uuid", "created_by", "archived_at"]
)
def test_registry_denies_system_fields(name):
    with pytest.raises(ValidationError):
        field_metadata("catalog.productvariant", name)


def test_pricing_and_credit_permissions():
    assert (
        field_metadata("catalog.productvariant", "selling_price")["permission"]
        == "pricing.manage"
    )
    assert get_target("catalog.storeassortment").scope == "store"
    with pytest.raises(ValidationError):
        field_metadata("sales.customer", "credit_limit")
