"""Enforce tenant equality across normal Django foreign keys in PostgreSQL."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("organizations", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE organizations_storemembership "
                "ADD CONSTRAINT org_store_member_store_tenant_fk "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE organizations_storemembership "
                "DROP CONSTRAINT org_store_member_store_tenant_fk"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE organizations_storemembership "
                "ADD CONSTRAINT org_store_member_member_tenant_fk "
                "FOREIGN KEY (organization_membership_id, organization_id) "
                "REFERENCES organizations_organizationmembership (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE organizations_storemembership "
                "DROP CONSTRAINT org_store_member_member_tenant_fk"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE organizations_invitation "
                "ADD CONSTRAINT org_invitation_store_tenant_fk "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE organizations_invitation "
                "DROP CONSTRAINT org_invitation_store_tenant_fk"
            ),
        ),
    ]
