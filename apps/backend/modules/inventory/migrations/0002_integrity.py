"""PostgreSQL tenant/parent integrity and append-only stock movement ledger."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("inventory", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocklocation "
                "ADD CONSTRAINT inv_scope_fk_1 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocklocation DROP CONSTRAINT inv_scope_fk_1",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocklocation "
                "ADD CONSTRAINT inv_scope_fk_2 "
                "FOREIGN KEY (parent_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocklocation DROP CONSTRAINT inv_scope_fk_2",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocklot "
                "ADD CONSTRAINT inv_scope_fk_3 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocklot DROP CONSTRAINT inv_scope_fk_3",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_serialitem "
                "ADD CONSTRAINT inv_scope_fk_4 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_serialitem DROP CONSTRAINT inv_scope_fk_4",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_serialitem "
                "ADD CONSTRAINT inv_scope_fk_5 "
                "FOREIGN KEY (current_location_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_serialitem DROP CONSTRAINT inv_scope_fk_5",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_serialitem "
                "ADD CONSTRAINT inv_scope_fk_6 "
                "FOREIGN KEY (weight_unit_id, organization_id) "
                "REFERENCES catalog_unitofmeasure (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_serialitem DROP CONSTRAINT inv_scope_fk_6",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_inventorybalance "
                "ADD CONSTRAINT inv_scope_fk_7 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_inventorybalance DROP CONSTRAINT inv_scope_fk_7",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_inventorybalance "
                "ADD CONSTRAINT inv_scope_fk_8 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_inventorybalance DROP CONSTRAINT inv_scope_fk_8",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_inventorybalance "
                "ADD CONSTRAINT inv_scope_fk_9 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_inventorybalance DROP CONSTRAINT inv_scope_fk_9",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_inventorybalance "
                "ADD CONSTRAINT inv_scope_fk_10 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_inventorybalance DROP CONSTRAINT inv_scope_fk_10",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockmovement "
                "ADD CONSTRAINT inv_scope_fk_11 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockmovement DROP CONSTRAINT inv_scope_fk_11",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockmovement "
                "ADD CONSTRAINT inv_scope_fk_12 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockmovement DROP CONSTRAINT inv_scope_fk_12",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockmovement "
                "ADD CONSTRAINT inv_scope_fk_13 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockmovement DROP CONSTRAINT inv_scope_fk_13",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockmovement "
                "ADD CONSTRAINT inv_scope_fk_14 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockmovement DROP CONSTRAINT inv_scope_fk_14",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockmovement "
                "ADD CONSTRAINT inv_scope_fk_15 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockmovement DROP CONSTRAINT inv_scope_fk_15",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockmovement "
                "ADD CONSTRAINT inv_scope_fk_16 "
                "FOREIGN KEY (base_unit_id, organization_id) "
                "REFERENCES catalog_unitofmeasure (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockmovement DROP CONSTRAINT inv_scope_fk_16",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustment "
                "ADD CONSTRAINT inv_scope_fk_17 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustment DROP CONSTRAINT inv_scope_fk_17",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustmentline "
                "ADD CONSTRAINT inv_scope_fk_18 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustmentline DROP CONSTRAINT inv_scope_fk_18",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustmentline "
                "ADD CONSTRAINT inv_scope_fk_19 "
                "FOREIGN KEY (adjustment_id, store_id, organization_id) "
                "REFERENCES inventory_stockadjustment (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustmentline DROP CONSTRAINT inv_scope_fk_19",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustmentline "
                "ADD CONSTRAINT inv_scope_fk_20 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustmentline DROP CONSTRAINT inv_scope_fk_20",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustmentline "
                "ADD CONSTRAINT inv_scope_fk_21 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustmentline DROP CONSTRAINT inv_scope_fk_21",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustmentline "
                "ADD CONSTRAINT inv_scope_fk_22 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustmentline DROP CONSTRAINT inv_scope_fk_22",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockadjustmentline "
                "ADD CONSTRAINT inv_scope_fk_23 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockadjustmentline DROP CONSTRAINT inv_scope_fk_23",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransfer "
                "ADD CONSTRAINT inv_scope_fk_24 "
                "FOREIGN KEY (source_location_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransfer DROP CONSTRAINT inv_scope_fk_24",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransfer "
                "ADD CONSTRAINT inv_scope_fk_25 "
                "FOREIGN KEY (destination_location_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransfer DROP CONSTRAINT inv_scope_fk_25",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransfer "
                "ADD CONSTRAINT inv_scope_fk_26 "
                "FOREIGN KEY (transit_location_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransfer DROP CONSTRAINT inv_scope_fk_26",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransferline "
                "ADD CONSTRAINT inv_scope_fk_27 "
                "FOREIGN KEY (transfer_id, organization_id) "
                "REFERENCES inventory_stocktransfer (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransferline DROP CONSTRAINT inv_scope_fk_27",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransferline "
                "ADD CONSTRAINT inv_scope_fk_28 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransferline DROP CONSTRAINT inv_scope_fk_28",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransferline "
                "ADD CONSTRAINT inv_scope_fk_29 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransferline DROP CONSTRAINT inv_scope_fk_29",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stocktransferline "
                "ADD CONSTRAINT inv_scope_fk_30 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stocktransferline DROP CONSTRAINT inv_scope_fk_30",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcount "
                "ADD CONSTRAINT inv_scope_fk_31 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcount DROP CONSTRAINT inv_scope_fk_31",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcount "
                "ADD CONSTRAINT inv_scope_fk_32 "
                "FOREIGN KEY (adjustment_id, store_id, organization_id) "
                "REFERENCES inventory_stockadjustment (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcount DROP CONSTRAINT inv_scope_fk_32",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcountline "
                "ADD CONSTRAINT inv_scope_fk_33 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcountline DROP CONSTRAINT inv_scope_fk_33",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcountline "
                "ADD CONSTRAINT inv_scope_fk_34 "
                "FOREIGN KEY (count_id, store_id, organization_id) "
                "REFERENCES inventory_stockcount (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcountline DROP CONSTRAINT inv_scope_fk_34",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcountline "
                "ADD CONSTRAINT inv_scope_fk_35 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcountline DROP CONSTRAINT inv_scope_fk_35",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcountline "
                "ADD CONSTRAINT inv_scope_fk_36 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcountline DROP CONSTRAINT inv_scope_fk_36",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcountline "
                "ADD CONSTRAINT inv_scope_fk_37 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcountline DROP CONSTRAINT inv_scope_fk_37",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_stockcountline "
                "ADD CONSTRAINT inv_scope_fk_38 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_stockcountline DROP CONSTRAINT inv_scope_fk_38",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_reorderpolicy "
                "ADD CONSTRAINT inv_scope_fk_39 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_reorderpolicy DROP CONSTRAINT inv_scope_fk_39",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE inventory_reorderpolicy "
                "ADD CONSTRAINT inv_scope_fk_40 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE inventory_reorderpolicy DROP CONSTRAINT inv_scope_fk_40",
        ),
        migrations.RunSQL(
            sql="""
                CREATE FUNCTION inventory_reject_movement_mutation()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    RAISE EXCEPTION 'Stock movements are append-only'
                        USING ERRCODE = '23514';
                END;
                $$;
                CREATE TRIGGER inventory_movement_append_only
                BEFORE UPDATE OR DELETE ON inventory_stockmovement
                FOR EACH ROW EXECUTE FUNCTION inventory_reject_movement_mutation();
            """,
            reverse_sql="""
                DROP TRIGGER inventory_movement_append_only ON inventory_stockmovement;
                DROP FUNCTION inventory_reject_movement_mutation();
            """,
        ),
    ]
