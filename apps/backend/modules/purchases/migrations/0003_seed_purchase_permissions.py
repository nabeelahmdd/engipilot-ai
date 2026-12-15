"""Seed procurement permissions with separate cost visibility."""

from django.db import migrations

PERMISSIONS = [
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
    "supplier_payment.manage"
]
GRANTS = {
    "OWNER": [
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
        "supplier_payment.manage"
    ],
    "ORG_ADMIN": [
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
        "supplier_payment.manage"
    ],
    "ORG_MEMBER": [],
    "STORE_MANAGER": [
        "supplier.read",
        "purchase.read",
        "purchase.create",
        "purchase.approve",
        "purchase.receive",
        "purchase.return"
    ],
    "INVENTORY_CLERK": [
        "supplier.read",
        "purchase.receive"
    ],
    "CASHIER": [],
    "STORE_VIEWER": []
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
        ("purchases", "0002_integrity"),
        ("inventory", "0003_seed_inventory_permissions"),
    ]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
