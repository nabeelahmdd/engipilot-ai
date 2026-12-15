"""Seed least-privilege sales and POS permissions."""

from django.db import migrations

PERMISSIONS = [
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
]
GRANTS = {
    "OWNER": [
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
    ],
    "ORG_ADMIN": [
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
    ],
    "ORG_MEMBER": [],
    "STORE_MANAGER": [
        "customer.read",
        "customer.manage",
        "customer.create",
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
        "sale.payment_record",
    ],
    "INVENTORY_CLERK": [],
    "CASHIER": [
        "customer.read",
        "customer.create",
        "pos.session_open",
        "pos.session_close",
        "sale.read",
        "sale.create",
        "sale.complete",
        "sale.payment_record",
    ],
    "STORE_VIEWER": [],
}


def seed_permissions(apps, schema_editor):
    permission_model = apps.get_model("organizations", "Permission")
    role_model = apps.get_model("organizations", "Role")
    grant_model = apps.get_model("organizations", "RolePermission")
    alias = schema_editor.connection.alias
    permissions = {}
    for code in PERMISSIONS:
        permission, _ = permission_model.objects.using(alias).get_or_create(
            code=code, defaults={"name": code.replace(".", " ").title()}
        )
        permissions[code] = permission
    for role_code, codes in GRANTS.items():
        role = role_model.objects.using(alias).get(code=role_code)
        for code in codes:
            grant_model.objects.using(alias).get_or_create(
                role=role, permission=permissions[code]
            )


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0002_integrity"),
        ("purchases", "0004_query_indexes"),
    ]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
