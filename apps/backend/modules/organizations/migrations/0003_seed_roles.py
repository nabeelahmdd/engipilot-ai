"""Freeze the initial business RBAC policy in a repeatable data migration."""

from django.db import migrations

ROLES = [
    ("OWNER", "Owner", "organization"),
    ("ORG_ADMIN", "Organization administrator", "organization"),
    ("ORG_MEMBER", "Organization member", "organization"),
    ("STORE_MANAGER", "Store manager", "store"),
    ("INVENTORY_CLERK", "Inventory clerk", "store"),
    ("CASHIER", "Cashier", "store"),
    ("STORE_VIEWER", "Store viewer", "store"),
]
PERMISSIONS = [
    ("organization.read", "View organization"),
    ("organization.update", "Update organization"),
    ("store.read", "View store"),
    ("store.create", "Create store"),
    ("store.update", "Update store"),
    ("staff.read", "View staff"),
    ("staff.invite", "Invite staff"),
    ("staff.manage", "Manage staff"),
    ("staff.revoke", "Revoke staff access"),
    ("role.read", "View roles"),
    ("role.assign", "Assign permitted roles"),
]
GRANTS = {
    "OWNER": [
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
    ],
    "ORG_ADMIN": [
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
    ],
    "ORG_MEMBER": [
        "organization.read",
    ],
    "STORE_MANAGER": [
        "store.read",
        "store.update",
        "staff.read",
        "staff.invite",
        "staff.manage",
        "staff.revoke",
        "role.read",
        "role.assign",
    ],
    "INVENTORY_CLERK": [
        "store.read",
    ],
    "CASHIER": [
        "store.read",
    ],
    "STORE_VIEWER": [
        "store.read",
    ],
}


def seed_roles(apps, schema_editor):
    role_model = apps.get_model("organizations", "Role")
    permission_model = apps.get_model("organizations", "Permission")
    grant_model = apps.get_model("organizations", "RolePermission")
    alias = schema_editor.connection.alias

    permissions = {}
    for code, name in PERMISSIONS:
        permission, _ = permission_model.objects.using(alias).get_or_create(
            code=code, defaults={"name": name}
        )
        permissions[code] = permission

    for code, name, scope in ROLES:
        role, _ = role_model.objects.using(alias).get_or_create(
            code=code, defaults={"name": name, "scope": scope}
        )
        if role.scope != scope:
            raise ValueError(f"Conflicting scope for system role {code}")
        for permission_code in GRANTS[code]:
            grant_model.objects.using(alias).get_or_create(
                role=role, permission=permissions[permission_code]
            )


class Migration(migrations.Migration):
    dependencies = [("organizations", "0002_tenant_constraints")]

    operations = [
        migrations.RunPython(seed_roles, migrations.RunPython.noop),
    ]
