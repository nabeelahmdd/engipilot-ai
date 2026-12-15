"""Seed catalog grants without broadening store-scoped organization authority."""

from django.db import migrations

PERMISSIONS = [
    "catalog.read",
    "catalog.create",
    "catalog.update",
    "catalog.archive",
    "assortment.read",
    "assortment.manage",
    "pricing.manage"
]
GRANTS = {
    "OWNER": [
        "catalog.read",
        "catalog.create",
        "catalog.update",
        "catalog.archive",
        "assortment.read",
        "assortment.manage",
        "pricing.manage"
    ],
    "ORG_ADMIN": [
        "catalog.read",
        "catalog.create",
        "catalog.update",
        "catalog.archive",
        "assortment.read",
        "assortment.manage",
        "pricing.manage"
    ],
    "ORG_MEMBER": [],
    "STORE_MANAGER": [
        "catalog.read",
        "assortment.read",
        "assortment.manage"
    ],
    "INVENTORY_CLERK": [
        "catalog.read",
        "assortment.read"
    ],
    "CASHIER": [
        "catalog.read",
        "assortment.read"
    ],
    "STORE_VIEWER": [
        "catalog.read",
        "assortment.read"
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
        ("catalog", "0002_tenant_constraints"),
        ("billing", "0003_seed_billing_registry"),
    ]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
