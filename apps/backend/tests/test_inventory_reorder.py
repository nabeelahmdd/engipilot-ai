from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from modules.inventory.models import ReorderPolicy
from tests.inventory_fixtures import make_inventory

pytestmark = pytest.mark.django_db


def test_reorder_policy_unique_and_valid():
    org, store, _, variant = make_inventory()
    policy = ReorderPolicy(
        organization=org,
        store=store,
        variant=variant,
        minimum_stock=Decimal(10),
        maximum_stock=Decimal(100),
        safety_stock=Decimal(5),
        lead_time_days=7,
        order_multiple=Decimal(12),
    )
    policy.full_clean()
    policy.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        ReorderPolicy.objects.create(organization=org, store=store, variant=variant)
    policy.maximum_stock = Decimal(5)
    with pytest.raises(IntegrityError), transaction.atomic():
        policy.save()


def test_order_multiple_positive():
    org, store, _, variant = make_inventory()
    with pytest.raises(IntegrityError), transaction.atomic():
        ReorderPolicy.objects.create(
            organization=org, store=store, variant=variant, order_multiple=0
        )
