"""Seed import permissions and the XLSX Boolean entitlement, not plans."""

from django.db import migrations

PERMISSIONS = [
    "import.template_read",
    "import.template_manage",
    "import.read",
    "import.upload",
    "import.review",
    "import.approve",
    "import.reject",
    "import.commit",
    "import.cancel",
    "import.export"
]
GRANTS = {
    "OWNER": [
        "import.template_read",
        "import.template_manage",
        "import.read",
        "import.upload",
        "import.review",
        "import.approve",
        "import.reject",
        "import.commit",
        "import.cancel",
        "import.export"
    ],
    "ORG_ADMIN": [
        "import.template_read",
        "import.template_manage",
        "import.read",
        "import.upload",
        "import.review",
        "import.approve",
        "import.reject",
        "import.commit",
        "import.cancel",
        "import.export"
    ],
    "ORG_MEMBER": [],
    "STORE_MANAGER": [
        "import.template_read",
        "import.read",
        "import.upload",
        "import.review",
        "import.approve",
        "import.reject",
        "import.commit",
        "import.cancel",
        "import.export"
    ],
    "INVENTORY_CLERK": [
        "import.template_read",
        "import.read",
        "import.upload"
    ],
    "CASHIER": [],
    "STORE_VIEWER": []
}


def seed_permissions(apps, schema_editor):
    feature_model = apps.get_model("billing", "Feature")
    feature, _ = feature_model.objects.using(schema_editor.connection.alias).get_or_create(
        code="imports.xlsx",
        defaults={"name": "XLSX import", "feature_type": "boolean", "unit": ""},
    )
    if feature.feature_type != "boolean" or feature.unit != "":
        raise ValueError("Conflicting XLSX feature definition.")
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
        ("imports", "0002_integrity"),
        ("sales", "0003_seed_sales_permissions"),
        ("billing", "0003_seed_billing_registry"),
    ]

    operations = [migrations.RunPython(seed_permissions, migrations.RunPython.noop)]
