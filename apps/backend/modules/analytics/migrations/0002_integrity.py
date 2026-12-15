"""PostgreSQL analytics tenant and JSON shape constraints."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("analytics", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql="ALTER TABLE analytics_dailystoremetric ADD CONSTRAINT ana_scope_fk_1 FOREIGN KEY (store_id, organization_id) REFERENCES organizations_store (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_dailystoremetric DROP CONSTRAINT ana_scope_fk_1",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_dailyskumetric ADD CONSTRAINT ana_scope_fk_2 FOREIGN KEY (store_id, organization_id) REFERENCES organizations_store (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_dailyskumetric DROP CONSTRAINT ana_scope_fk_2",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_dailyskumetric ADD CONSTRAINT ana_scope_fk_3 FOREIGN KEY (variant_id, organization_id) REFERENCES catalog_productvariant (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_dailyskumetric DROP CONSTRAINT ana_scope_fk_3",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_dailyskumetric ADD CONSTRAINT ana_scope_fk_4 FOREIGN KEY (base_unit_id, organization_id) REFERENCES catalog_unitofmeasure (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_dailyskumetric DROP CONSTRAINT ana_scope_fk_4",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_dailysuppliermetric ADD CONSTRAINT ana_scope_fk_5 FOREIGN KEY (store_id, organization_id) REFERENCES organizations_store (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_dailysuppliermetric DROP CONSTRAINT ana_scope_fk_5",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_dailysuppliermetric ADD CONSTRAINT ana_scope_fk_6 FOREIGN KEY (supplier_id, organization_id) REFERENCES purchases_supplier (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_dailysuppliermetric DROP CONSTRAINT ana_scope_fk_6",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_analyticsruleconfig ADD CONSTRAINT ana_scope_fk_7 FOREIGN KEY (store_id, organization_id) REFERENCES organizations_store (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_analyticsruleconfig DROP CONSTRAINT ana_scope_fk_7",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_scope_fk_8 FOREIGN KEY (store_id, organization_id) REFERENCES organizations_store (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_scope_fk_8",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_scope_fk_9 FOREIGN KEY (variant_id, organization_id) REFERENCES catalog_productvariant (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_scope_fk_9",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_scope_fk_10 FOREIGN KEY (supplier_id, organization_id) REFERENCES purchases_supplier (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_scope_fk_10",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_scope_fk_11 FOREIGN KEY (lot_id, variant_id, organization_id) REFERENCES inventory_stocklot (id, variant_id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_scope_fk_11",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_scope_fk_12 FOREIGN KEY (rule_config_id, organization_id) REFERENCES analytics_analyticsruleconfig (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_scope_fk_12",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_insight_evidence_json CHECK (jsonb_typeof(evidence) = 'object')",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_insight_evidence_json",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE analytics_insightsnapshot ADD CONSTRAINT ana_insight_recommendation_json CHECK (jsonb_typeof(recommendation) = 'object')",
            reverse_sql="ALTER TABLE analytics_insightsnapshot DROP CONSTRAINT ana_insight_recommendation_json",
        ),
    ]
