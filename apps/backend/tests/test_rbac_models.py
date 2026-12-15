from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from modules.organizations.models import Permission, Role, RolePermission

pytestmark = pytest.mark.django_db


def test_default_roles_and_scope() -> None:
    assert set(Role.objects.values_list("code", flat=True)) == {
        "OWNER",
        "ORG_ADMIN",
        "ORG_MEMBER",
        "STORE_MANAGER",
        "INVENTORY_CLERK",
        "CASHIER",
        "STORE_VIEWER",
    }
    assert Role.objects.filter(scope="organization").count() == 3
    assert Role.objects.filter(scope="store").count() == 4
    assert set(Permission.objects.values_list("code", flat=True)) == {
        "organization.read",
        "organization.update",
        "store.read",
        "store.create",
        "store.update",
        "staff.read",
        "staff.invite",
        "staff.manage",
        "staff.revoke",
        "role.read",
        "role.assign",
        "billing.read",
        "billing.manage",
        "catalog.read",
        "catalog.create",
        "catalog.update",
        "catalog.archive",
        "assortment.read",
        "assortment.manage",
        "pricing.manage",
        "inventory.read",
        "inventory.receive",
        "inventory.adjust",
        "inventory.transfer",
        "inventory.count",
        "inventory.count_approve",
        "inventory.location_manage",
        "inventory.cost_read",
        "inventory.reorder_manage",
        "supplier.read",
        "supplier.manage",
        "purchase.read",
        "purchase.create",
        "purchase.approve",
        "purchase.receive",
        "purchase.return",
        "purchase.cost_read",
        "purchase.invoice_manage",
        "supplier_payment.read",
        "supplier_payment.manage",
        "customer.read",
        "customer.manage",
        "customer.create",
        "customer.credit_manage",
        "pos.register_manage",
        "pos.session_open",
        "pos.session_close",
        "pos.cash_manage",
        "sale.read",
        "sale.create",
        "sale.complete",
        "sale.discount_approve",
        "sale.return",
        "sale.refund",
        "sale.cost_read",
        "sale.payment_record",
        "import.template_read",
        "import.template_manage",
        "import.read",
        "import.upload",
        "import.review",
        "import.approve",
        "import.reject",
        "import.commit",
        "import.cancel",
        "import.export",
        "analytics.read",
        "analytics.advanced_read",
        "analytics.cost_read",
        "analytics.rules_manage",
        "analytics.refresh",
        "analytics.insight_manage",
    }


def test_cashier_and_member_have_no_staff_management_grants() -> None:
    for code in ("CASHIER", "ORG_MEMBER", "INVENTORY_CLERK", "STORE_VIEWER"):
        assert not RolePermission.objects.filter(
            role__code=code, permission__code="staff.manage"
        ).exists()
    assert RolePermission.objects.filter(
        role__code="STORE_MANAGER", permission__code="staff.manage"
    ).exists()
    assert not RolePermission.objects.filter(
        role__code="STORE_MANAGER", permission__code="store.create"
    ).exists()


def test_duplicate_role_permission_rejected() -> None:
    grant = RolePermission.objects.get(
        role__code="OWNER", permission__code="store.create"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        RolePermission.objects.create(role=grant.role, permission=grant.permission)
    with pytest.raises(IntegrityError), transaction.atomic():
        Role.objects.create(code="OWNER", name="Duplicate", scope="organization")
    with pytest.raises(IntegrityError), transaction.atomic():
        Permission.objects.create(code="store.create", name="Duplicate")


def test_seed_is_idempotent() -> None:
    migration = import_module("modules.organizations.migrations.0003_seed_roles")
    counts = (
        Role.objects.count(),
        Permission.objects.count(),
        RolePermission.objects.count(),
    )
    with connection.schema_editor(atomic=False) as editor:
        migration.seed_roles(apps, editor)
        migration.seed_roles(apps, editor)
    assert counts == (
        Role.objects.count(),
        Permission.objects.count(),
        RolePermission.objects.count(),
    )
