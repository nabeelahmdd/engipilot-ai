"""Reject cross-organization usage records, including direct SQL writes."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("billing", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE billing_usagecounter "
                "ADD CONSTRAINT bill_usage_subscription_tenant_fk "
                "FOREIGN KEY (subscription_id, organization_id) "
                "REFERENCES billing_subscription (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE billing_usagecounter "
                "DROP CONSTRAINT bill_usage_subscription_tenant_fk"
            ),
        ),
    ]
