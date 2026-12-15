"""Seed scoped inventory permissions."""

from django.db import migrations

PERMISSIONS = [
    "inventory.read",
    "inventory.receive",
    "inventory.adjust",
    "inventory.transfer",
    "inventory.count",
    "inventory.count_approve",
    "inventory.location_manage",
    "inventory.cost_read",
    "inventory.reorder_manage"
]
GRANTS = {
    "OWNER": [
        "inventory.read",
        "inventory.receive",
        "inventory.adjust",
        "inventory.transfer",
        "inventory.count",
        "inventory.count_approve",
        "inventory.location_manage",
        "inventory.cost_read",
        "inventory.reorder_manage"
    ],
    "ORG_ADMIN": [
        "inventory.read",
        "inventory.receive",
        "inventory.adjust",
        "inventory.transfer",
        "inventory.count",
        "inventory.count_approve",
        "inventory.location_manage",
        "inventory.cost_read",
        "inventory.reorder_manage"
    ],
    "ORG_MEMBER": [],
    "STORE_MANAGER": [
        "inventory.read",
        "inventory.receive",
        "inventory.adjust",
        "inventory.transfer",
        "inventory.count",
        "inventory.count_approve",
        "inventory.location_manage",
        "inventory.reorder_manage"
    ],
    "INVENTORY_CLERK": [
        "inventory.read",
        "inventory.receive",
        "inventory.count"
    ],
    "CASHIER": [
        "inventory.read"
    ],
    "STORE_VIEWER": [
        "inventory.read"
    ]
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
        ("inventory", "0002_integrity"),
        ("catalog", "0003_seed_catalog_permissions"),
    ]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
