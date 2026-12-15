"""Seed analytics permissions; entitlements already exist."""

from django.db import migrations

PERMISSIONS = [
    "analytics.read",
    "analytics.advanced_read",
    "analytics.cost_read",
    "analytics.rules_manage",
    "analytics.refresh",
    "analytics.insight_manage"
]
GRANTS = {
    "OWNER": [
        "analytics.read",
        "analytics.advanced_read",
        "analytics.cost_read",
        "analytics.rules_manage",
        "analytics.refresh",
        "analytics.insight_manage"
    ],
    "ORG_ADMIN": [
        "analytics.read",
        "analytics.advanced_read",
        "analytics.cost_read",
        "analytics.rules_manage",
        "analytics.refresh",
        "analytics.insight_manage"
    ],
    "ORG_MEMBER": [],
    "STORE_MANAGER": [
        "analytics.read",
        "analytics.advanced_read",
        "analytics.insight_manage"
    ],
    "INVENTORY_CLERK": [],
    "CASHIER": [],
    "STORE_VIEWER": [
        "analytics.read"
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
        ("analytics", "0002_integrity"),
        ("imports", "0003_seed_import_registry"),
    ]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
