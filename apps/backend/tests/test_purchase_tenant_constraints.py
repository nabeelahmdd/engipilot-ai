from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from modules.organizations.models import RolePermission
from modules.purchases.models import Supplier, SupplierPaymentAllocation
from tests.organization_fixtures import make_org, make_store
from tests.purchase_fixtures import (
    make_invoice,
    make_payment,
    make_purchase,
    make_receipt,
)

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("relation", ["supplier", "store"])
def test_order_tenant_consistency(relation):
    *_, order, _ = make_purchase()
    other = make_org("other")
    if relation == "supplier":
        order.supplier = Supplier.objects.create(
            organization=other,
            name="Other",
            code="DIST",
            country_code="IN",
            currency_code="INR",
        )
    else:
        order.store = make_store(other)
    with pytest.raises(IntegrityError), transaction.atomic():
        order.save()


def test_receipt_location_store_consistency():
    from modules.inventory.models import StockLocation

    data = make_purchase()
    org = data[0]
    _, item = make_receipt(data)
    store = make_store(org, "OTHER")
    item.location = StockLocation.objects.create(
        organization=org, store=store, code="OTHER", name="Other"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        item.save()


def test_payment_supplier_consistency():
    data = make_purchase()
    org, _, _, _, _, supplier, _, _ = data
    invoice = make_invoice(data)
    payment = make_payment(data)
    other = Supplier.objects.create(
        organization=org,
        name="Other",
        code="OTHER",
        country_code="IN",
        currency_code="INR",
    )
    payment.supplier = other
    payment.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        SupplierPaymentAllocation.objects.create(
            organization=org,
            supplier=supplier,
            currency_code="INR",
            invoice=invoice,
            payment=payment,
            allocated_amount=Decimal(1),
        )


def test_permission_seed_is_scoped_and_idempotent():
    assert RolePermission.objects.filter(
        role__code="OWNER", permission__code="supplier_payment.manage"
    ).exists()
    assert RolePermission.objects.filter(
        role__code="INVENTORY_CLERK", permission__code="purchase.receive"
    ).exists()
    assert not RolePermission.objects.filter(
        role__scope="store",
        permission__code__in=[
            "purchase.cost_read",
            "supplier_payment.manage",
            "supplier.manage",
        ],
    ).exists()
    migration = import_module(
        "modules.purchases.migrations.0003_seed_purchase_permissions"
    )
    count = RolePermission.objects.count()
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_permissions(apps, editor)
        migration.seed_permissions(apps, editor)
    assert RolePermission.objects.count() == count
