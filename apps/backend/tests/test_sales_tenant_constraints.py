from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from modules.organizations.models import RolePermission
from modules.sales.models import Sale
from tests.inventory_fixtures import make_location
from tests.organization_fixtures import make_store
from tests.sales_fixtures import make_allocation, make_sale

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("relation", ["customer", "session", "variant"])
def test_cross_tenant_sales_relations(relation):
    data = make_sale("first")
    other = make_sale("second")
    sale, line = data[-2:]
    with pytest.raises(IntegrityError), transaction.atomic():
        if relation == "customer":
            sale.customer = other[5]
            sale.save()
        elif relation == "session":
            sale.pos_session = other[7]
            sale.save()
        else:
            line.variant = other[3]
            line.save()


def test_sale_allocation_location_matches_store():
    data = make_sale()
    org = data[0]
    location = make_location(org, make_store(org, "OTHER"))
    with pytest.raises(IntegrityError), transaction.atomic():
        make_allocation(data, location=location).save()


def test_sale_allocation_cannot_reference_another_sale_line():
    data = make_sale()
    org, store, _, _, actor, _, _, session, sale, line = data
    other = Sale.objects.create(
        organization=org,
        store=store,
        pos_session=session,
        cashier=actor,
        reference_number="SALE-002",
        currency_code="INR",
    )
    line.sale = other
    line.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        make_allocation(data, sale=sale, sale_line=line).save()


def test_sales_seed_least_privilege_and_idempotency():
    assert RolePermission.objects.filter(
        role__code="CASHIER", permission__code="customer.create"
    ).exists()
    assert not RolePermission.objects.filter(
        role__code="CASHIER",
        permission__code__in=[
            "customer.manage",
            "customer.credit_manage",
            "sale.cost_read",
            "sale.refund",
            "sale.return",
        ],
    ).exists()
    assert RolePermission.objects.filter(
        role__code="OWNER", permission__code="sale.cost_read"
    ).exists()
    migration = import_module("modules.sales.migrations.0003_seed_sales_permissions")
    count = RolePermission.objects.count()
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_permissions(apps, editor)
        migration.seed_permissions(apps, editor)
    assert RolePermission.objects.count() == count
