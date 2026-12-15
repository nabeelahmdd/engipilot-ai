"""Freeze stable feature and billing permission identifiers, not prices."""

from django.db import migrations

FEATURES = [
    ("stores.max_count", "Store limit", "resource_limit", "store"),
    ("staff.max_count", "Staff limit", "resource_limit", "staff"),
    ("catalog.max_skus", "SKU limit", "resource_limit", "sku"),
    ("inventory.enabled", "Inventory management", "boolean", ""),
    ("pos.enabled", "Point of sale", "boolean", ""),
    ("imports.csv", "CSV import", "boolean", ""),
    ("imports.pdf", "PDF import", "boolean", ""),
    ("imports.image", "Image import", "boolean", ""),
    ("imports.pages", "Imported pages", "metered_quota", "page"),
    ("analytics.basic", "Basic analytics", "boolean", ""),
    ("analytics.advanced", "Advanced analytics", "boolean", ""),
    ("ai.enabled", "AI assistant", "boolean", ""),
    ("ai.credits", "AI credits", "metered_quota", "credit"),
]
GRANTS = {
    "OWNER": ["billing.read", "billing.manage"],
    "ORG_ADMIN": ["billing.read"],
}
PERMISSIONS = [
    ("billing.read", "View subscription and billing"),
    ("billing.manage", "Manage subscription and billing"),
]


def seed_registry(apps, schema_editor):
    feature_model = apps.get_model("billing", "Feature")
    role_model = apps.get_model("organizations", "Role")
    permission_model = apps.get_model("organizations", "Permission")
    grant_model = apps.get_model("organizations", "RolePermission")
    alias = schema_editor.connection.alias

    for code, name, kind, unit in FEATURES:
        feature, _ = feature_model.objects.using(alias).get_or_create(
            code=code, defaults={"name": name, "feature_type": kind, "unit": unit}
        )
        if feature.feature_type != kind or feature.unit != unit:
            raise ValueError(f"Conflicting definition for feature {code}")

    permissions = {}
    for code, name in PERMISSIONS:
        permission, _ = permission_model.objects.using(alias).get_or_create(
            code=code, defaults={"name": name}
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
        ("billing", "0002_usage_tenant_constraint"),
        ("organizations", "0003_seed_roles"),
    ]

    operations = [migrations.RunPython(seed_registry, migrations.RunPython.noop)]
