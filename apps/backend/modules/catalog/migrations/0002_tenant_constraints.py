"""Database-enforced tenant and parent consistency for catalog relations."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_category "
                "ADD CONSTRAINT cat_tenant_fk_1 "
                "FOREIGN KEY (parent_id, organization_id) "
                "REFERENCES catalog_category (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_category DROP CONSTRAINT cat_tenant_fk_1"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_product "
                "ADD CONSTRAINT cat_tenant_fk_2 "
                "FOREIGN KEY (category_id, organization_id) "
                "REFERENCES catalog_category (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_product DROP CONSTRAINT cat_tenant_fk_2"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_product "
                "ADD CONSTRAINT cat_tenant_fk_3 "
                "FOREIGN KEY (brand_id, organization_id) "
                "REFERENCES catalog_brand (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_product DROP CONSTRAINT cat_tenant_fk_3"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productvariant "
                "ADD CONSTRAINT cat_tenant_fk_4 "
                "FOREIGN KEY (product_id, organization_id) "
                "REFERENCES catalog_product (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productvariant DROP CONSTRAINT cat_tenant_fk_4"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productvariant "
                "ADD CONSTRAINT cat_tenant_fk_5 "
                "FOREIGN KEY (base_unit_id, organization_id) "
                "REFERENCES catalog_unitofmeasure (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productvariant DROP CONSTRAINT cat_tenant_fk_5"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productpackaging "
                "ADD CONSTRAINT cat_tenant_fk_6 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productpackaging DROP CONSTRAINT cat_tenant_fk_6"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productidentifier "
                "ADD CONSTRAINT cat_tenant_fk_7 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productidentifier DROP CONSTRAINT cat_tenant_fk_7"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productidentifier "
                "ADD CONSTRAINT cat_tenant_fk_8 "
                "FOREIGN KEY (packaging_id, variant_id, organization_id) "
                "REFERENCES catalog_productpackaging (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productidentifier DROP CONSTRAINT cat_tenant_fk_8"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productimage "
                "ADD CONSTRAINT cat_tenant_fk_9 "
                "FOREIGN KEY (product_id, organization_id) "
                "REFERENCES catalog_product (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productimage DROP CONSTRAINT cat_tenant_fk_9"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productimage "
                "ADD CONSTRAINT cat_tenant_fk_10 "
                "FOREIGN KEY (variant_id, product_id, organization_id) "
                "REFERENCES catalog_productvariant (id, product_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productimage DROP CONSTRAINT cat_tenant_fk_10"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_attributedefinition "
                "ADD CONSTRAINT cat_tenant_fk_11 "
                "FOREIGN KEY (unit_id, organization_id) "
                "REFERENCES catalog_unitofmeasure (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_attributedefinition DROP CONSTRAINT cat_tenant_fk_11"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_attributeoption "
                "ADD CONSTRAINT cat_tenant_fk_12 "
                "FOREIGN KEY (attribute_id, organization_id) "
                "REFERENCES catalog_attributedefinition (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_attributeoption DROP CONSTRAINT cat_tenant_fk_12"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_categoryattribute "
                "ADD CONSTRAINT cat_tenant_fk_13 "
                "FOREIGN KEY (category_id, organization_id) "
                "REFERENCES catalog_category (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_categoryattribute DROP CONSTRAINT cat_tenant_fk_13"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_categoryattribute "
                "ADD CONSTRAINT cat_tenant_fk_14 "
                "FOREIGN KEY (attribute_id, organization_id) "
                "REFERENCES catalog_attributedefinition (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_categoryattribute DROP CONSTRAINT cat_tenant_fk_14"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_storeassortment "
                "ADD CONSTRAINT cat_tenant_fk_15 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_storeassortment DROP CONSTRAINT cat_tenant_fk_15"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_storeassortment "
                "ADD CONSTRAINT cat_tenant_fk_16 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_storeassortment DROP CONSTRAINT cat_tenant_fk_16"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productattributevalue "
                "ADD CONSTRAINT cat_tenant_fk_17 "
                "FOREIGN KEY (product_id, organization_id) "
                "REFERENCES catalog_product (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productattributevalue DROP CONSTRAINT cat_tenant_fk_17"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productattributevalue "
                "ADD CONSTRAINT cat_tenant_fk_18 "
                "FOREIGN KEY (attribute_id, organization_id) "
                "REFERENCES catalog_attributedefinition (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productattributevalue DROP CONSTRAINT cat_tenant_fk_18"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_productattributevalue "
                "ADD CONSTRAINT cat_tenant_fk_19 "
                "FOREIGN KEY (option_id, attribute_id, organization_id) "
                "REFERENCES catalog_attributeoption (id, attribute_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_productattributevalue DROP CONSTRAINT cat_tenant_fk_19"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_variantattributevalue "
                "ADD CONSTRAINT cat_tenant_fk_20 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_variantattributevalue DROP CONSTRAINT cat_tenant_fk_20"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_variantattributevalue "
                "ADD CONSTRAINT cat_tenant_fk_21 "
                "FOREIGN KEY (attribute_id, organization_id) "
                "REFERENCES catalog_attributedefinition (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_variantattributevalue DROP CONSTRAINT cat_tenant_fk_21"
            ),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE catalog_variantattributevalue "
                "ADD CONSTRAINT cat_tenant_fk_22 "
                "FOREIGN KEY (option_id, attribute_id, organization_id) "
                "REFERENCES catalog_attributeoption (id, attribute_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql=(
                "ALTER TABLE catalog_variantattributevalue DROP CONSTRAINT cat_tenant_fk_22"
            ),
        ),
    ]
