"""PostgreSQL tenant, store and original-sale relationship constraints."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("sales", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_posregister "
                "ADD CONSTRAINT sal_scope_fk_1 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_posregister DROP CONSTRAINT sal_scope_fk_1",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_posregister "
                "ADD CONSTRAINT sal_scope_fk_2 "
                "FOREIGN KEY (default_stock_location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_posregister DROP CONSTRAINT sal_scope_fk_2",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_possession "
                "ADD CONSTRAINT sal_scope_fk_3 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_possession DROP CONSTRAINT sal_scope_fk_3",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_possession "
                "ADD CONSTRAINT sal_scope_fk_4 "
                "FOREIGN KEY (register_id, store_id, organization_id) "
                "REFERENCES sales_posregister (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_possession DROP CONSTRAINT sal_scope_fk_4",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_cashmovement "
                "ADD CONSTRAINT sal_scope_fk_5 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_cashmovement DROP CONSTRAINT sal_scope_fk_5",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_cashmovement "
                "ADD CONSTRAINT sal_scope_fk_6 "
                "FOREIGN KEY (session_id, store_id, currency_code, organization_id) "
                "REFERENCES sales_possession (id, store_id, currency_code, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_cashmovement DROP CONSTRAINT sal_scope_fk_6",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_sale "
                "ADD CONSTRAINT sal_scope_fk_7 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_sale DROP CONSTRAINT sal_scope_fk_7",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_sale "
                "ADD CONSTRAINT sal_scope_fk_8 "
                "FOREIGN KEY (pos_session_id, store_id, cashier_id, currency_code, "
                "organization_id) "
                "REFERENCES sales_possession (id, store_id, cashier_id, "
                "currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_sale DROP CONSTRAINT sal_scope_fk_8",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_sale "
                "ADD CONSTRAINT sal_scope_fk_9 "
                "FOREIGN KEY (customer_id, organization_id) "
                "REFERENCES sales_customer (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_sale DROP CONSTRAINT sal_scope_fk_9",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_saleline "
                "ADD CONSTRAINT sal_scope_fk_10 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_saleline DROP CONSTRAINT sal_scope_fk_10",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_saleline "
                "ADD CONSTRAINT sal_scope_fk_11 "
                "FOREIGN KEY (sale_id, store_id, organization_id) "
                "REFERENCES sales_sale (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_saleline DROP CONSTRAINT sal_scope_fk_11",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_saleline "
                "ADD CONSTRAINT sal_scope_fk_12 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_saleline DROP CONSTRAINT sal_scope_fk_12",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_saleline "
                "ADD CONSTRAINT sal_scope_fk_13 "
                "FOREIGN KEY (packaging_id, variant_id, organization_id) "
                "REFERENCES catalog_productpackaging (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_saleline DROP CONSTRAINT sal_scope_fk_13",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_saleline "
                "ADD CONSTRAINT sal_scope_fk_14 "
                "FOREIGN KEY (base_unit_id, organization_id) "
                "REFERENCES catalog_unitofmeasure (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_saleline DROP CONSTRAINT sal_scope_fk_14",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_15 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_15",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_16 "
                "FOREIGN KEY (sale_id, store_id, organization_id) "
                "REFERENCES sales_sale (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_16",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_17 "
                "FOREIGN KEY (sale_line_id, sale_id, store_id, variant_id, "
                "organization_id) "
                "REFERENCES sales_saleline (id, sale_id, store_id, variant_id, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_17",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_18 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_18",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_19 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_19",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_20 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_20",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salestockallocation "
                "ADD CONSTRAINT sal_scope_fk_21 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salestockallocation DROP CONSTRAINT sal_scope_fk_21",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salepayment "
                "ADD CONSTRAINT sal_scope_fk_22 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salepayment DROP CONSTRAINT sal_scope_fk_22",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salepayment "
                "ADD CONSTRAINT sal_scope_fk_23 "
                "FOREIGN KEY (sale_id, store_id, currency_code, organization_id) "
                "REFERENCES sales_sale (id, store_id, currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salepayment DROP CONSTRAINT sal_scope_fk_23",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salepayment "
                "ADD CONSTRAINT sal_scope_fk_24 "
                "FOREIGN KEY (pos_session_id, store_id, currency_code, "
                "organization_id) "
                "REFERENCES sales_possession (id, store_id, currency_code, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salepayment DROP CONSTRAINT sal_scope_fk_24",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturn "
                "ADD CONSTRAINT sal_scope_fk_25 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturn DROP CONSTRAINT sal_scope_fk_25",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturn "
                "ADD CONSTRAINT sal_scope_fk_26 "
                "FOREIGN KEY (original_sale_id, store_id, currency_code, "
                "organization_id) "
                "REFERENCES sales_sale (id, store_id, currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturn DROP CONSTRAINT sal_scope_fk_26",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturn "
                "ADD CONSTRAINT sal_scope_fk_27 "
                "FOREIGN KEY (pos_session_id, store_id, currency_code, "
                "organization_id) "
                "REFERENCES sales_possession (id, store_id, currency_code, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturn DROP CONSTRAINT sal_scope_fk_27",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturnline "
                "ADD CONSTRAINT sal_scope_fk_28 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturnline DROP CONSTRAINT sal_scope_fk_28",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturnline "
                "ADD CONSTRAINT sal_scope_fk_29 "
                "FOREIGN KEY (sale_return_id, original_sale_id, store_id, "
                "organization_id) "
                "REFERENCES sales_salereturn (id, original_sale_id, store_id, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturnline DROP CONSTRAINT sal_scope_fk_29",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturnline "
                "ADD CONSTRAINT sal_scope_fk_30 "
                "FOREIGN KEY (original_sale_id, organization_id) "
                "REFERENCES sales_sale (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturnline DROP CONSTRAINT sal_scope_fk_30",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturnline "
                "ADD CONSTRAINT sal_scope_fk_31 "
                "FOREIGN KEY (original_sale_line_id, original_sale_id, store_id, "
                "variant_id, organization_id) "
                "REFERENCES sales_saleline (id, sale_id, store_id, variant_id, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturnline DROP CONSTRAINT sal_scope_fk_31",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salereturnline "
                "ADD CONSTRAINT sal_scope_fk_32 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salereturnline DROP CONSTRAINT sal_scope_fk_32",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_33 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_33",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_34 "
                "FOREIGN KEY (sale_return_id, store_id, organization_id) "
                "REFERENCES sales_salereturn (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_34",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_35 "
                "FOREIGN KEY (return_line_id, sale_return_id, store_id, "
                "original_sale_line_id, variant_id, organization_id) "
                "REFERENCES sales_salereturnline (id, sale_return_id, store_id, "
                "original_sale_line_id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_35",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_36 "
                "FOREIGN KEY (original_sale_line_id, organization_id) "
                "REFERENCES sales_saleline (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_36",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_37 "
                "FOREIGN KEY (original_stock_allocation_id, original_sale_line_id, "
                "store_id, variant_id, organization_id) "
                "REFERENCES sales_salestockallocation (id, sale_line_id, store_id, "
                "variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_37",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_38 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_38",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_39 "
                "FOREIGN KEY (destination_location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_39",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_40 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_40",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_returnstockallocation "
                "ADD CONSTRAINT sal_scope_fk_41 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_returnstockallocation DROP CONSTRAINT sal_scope_fk_41",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salerefund "
                "ADD CONSTRAINT sal_scope_fk_42 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salerefund DROP CONSTRAINT sal_scope_fk_42",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salerefund "
                "ADD CONSTRAINT sal_scope_fk_43 "
                "FOREIGN KEY (sale_return_id, original_sale_id, store_id, "
                "currency_code, organization_id) "
                "REFERENCES sales_salereturn (id, original_sale_id, store_id, "
                "currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salerefund DROP CONSTRAINT sal_scope_fk_43",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salerefund "
                "ADD CONSTRAINT sal_scope_fk_44 "
                "FOREIGN KEY (original_sale_id, store_id, currency_code, "
                "organization_id) "
                "REFERENCES sales_sale (id, store_id, currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salerefund DROP CONSTRAINT sal_scope_fk_44",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salerefund "
                "ADD CONSTRAINT sal_scope_fk_45 "
                "FOREIGN KEY (original_payment_id, original_sale_id, store_id, "
                "currency_code, organization_id) "
                "REFERENCES sales_salepayment (id, sale_id, store_id, "
                "currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salerefund DROP CONSTRAINT sal_scope_fk_45",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_salerefund "
                "ADD CONSTRAINT sal_scope_fk_46 "
                "FOREIGN KEY (pos_session_id, store_id, currency_code, "
                "organization_id) "
                "REFERENCES sales_possession (id, store_id, currency_code, "
                "organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE sales_salerefund DROP CONSTRAINT sal_scope_fk_46",
        ),
    ]
