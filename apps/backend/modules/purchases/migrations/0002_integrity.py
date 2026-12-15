"""PostgreSQL procurement tenant, supplier, currency and parent constraints."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("purchases", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierproduct "
                "ADD CONSTRAINT pur_scope_fk_1 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierproduct DROP CONSTRAINT pur_scope_fk_1",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierproduct "
                "ADD CONSTRAINT pur_scope_fk_2 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierproduct DROP CONSTRAINT pur_scope_fk_2",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierproduct "
                "ADD CONSTRAINT pur_scope_fk_3 "
                "FOREIGN KEY (packaging_id, variant_id, organization_id) "
                "REFERENCES catalog_productpackaging (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierproduct DROP CONSTRAINT pur_scope_fk_3",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorder "
                "ADD CONSTRAINT pur_scope_fk_4 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorder DROP CONSTRAINT pur_scope_fk_4",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorder "
                "ADD CONSTRAINT pur_scope_fk_5 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorder DROP CONSTRAINT pur_scope_fk_5",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorderline "
                "ADD CONSTRAINT pur_scope_fk_6 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorderline DROP CONSTRAINT pur_scope_fk_6",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorderline "
                "ADD CONSTRAINT pur_scope_fk_7 "
                "FOREIGN KEY (purchase_order_id, supplier_id, organization_id) "
                "REFERENCES purchases_purchaseorder (id, supplier_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorderline DROP CONSTRAINT pur_scope_fk_7",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorderline "
                "ADD CONSTRAINT pur_scope_fk_8 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorderline DROP CONSTRAINT pur_scope_fk_8",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorderline "
                "ADD CONSTRAINT pur_scope_fk_9 "
                "FOREIGN KEY (packaging_id, variant_id, organization_id) "
                "REFERENCES catalog_productpackaging (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorderline DROP CONSTRAINT pur_scope_fk_9",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseorderline "
                "ADD CONSTRAINT pur_scope_fk_10 "
                "FOREIGN KEY (supplier_product_id, supplier_id, variant_id, organization_id) "
                "REFERENCES purchases_supplierproduct (id, supplier_id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseorderline DROP CONSTRAINT pur_scope_fk_10",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceipt "
                "ADD CONSTRAINT pur_scope_fk_11 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceipt DROP CONSTRAINT pur_scope_fk_11",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceipt "
                "ADD CONSTRAINT pur_scope_fk_12 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceipt DROP CONSTRAINT pur_scope_fk_12",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceipt "
                "ADD CONSTRAINT pur_scope_fk_13 "
                "FOREIGN KEY (purchase_order_id, store_id, supplier_id, organization_id) "
                "REFERENCES purchases_purchaseorder (id, store_id, supplier_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceipt DROP CONSTRAINT pur_scope_fk_13",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_14 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_14",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_15 "
                "FOREIGN KEY (purchase_order_id, organization_id) "
                "REFERENCES purchases_purchaseorder (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_15",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_16 "
                "FOREIGN KEY (goods_receipt_id, store_id, purchase_order_id, organization_id) "
                "REFERENCES purchases_goodsreceipt (id, store_id, purchase_order_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_16",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_17 "
                "FOREIGN KEY (purchase_order_line_id, purchase_order_id, variant_id, organization_id) "
                "REFERENCES purchases_purchaseorderline (id, purchase_order_id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_17",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_18 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_18",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_19 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_19",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_20 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_20",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_goodsreceiptline "
                "ADD CONSTRAINT pur_scope_fk_21 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_goodsreceiptline DROP CONSTRAINT pur_scope_fk_21",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseexpense "
                "ADD CONSTRAINT pur_scope_fk_22 "
                "FOREIGN KEY (goods_receipt_id, organization_id) "
                "REFERENCES purchases_goodsreceipt (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseexpense DROP CONSTRAINT pur_scope_fk_22",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseexpenseallocation "
                "ADD CONSTRAINT pur_scope_fk_23 "
                "FOREIGN KEY (goods_receipt_id, organization_id) "
                "REFERENCES purchases_goodsreceipt (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseexpenseallocation DROP CONSTRAINT pur_scope_fk_23",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseexpenseallocation "
                "ADD CONSTRAINT pur_scope_fk_24 "
                "FOREIGN KEY (expense_id, goods_receipt_id, organization_id) "
                "REFERENCES purchases_purchaseexpense (id, goods_receipt_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseexpenseallocation DROP CONSTRAINT pur_scope_fk_24",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseexpenseallocation "
                "ADD CONSTRAINT pur_scope_fk_25 "
                "FOREIGN KEY (receipt_line_id, goods_receipt_id, organization_id) "
                "REFERENCES purchases_goodsreceiptline (id, goods_receipt_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseexpenseallocation DROP CONSTRAINT pur_scope_fk_25",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoice "
                "ADD CONSTRAINT pur_scope_fk_26 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoice DROP CONSTRAINT pur_scope_fk_26",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoice "
                "ADD CONSTRAINT pur_scope_fk_27 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoice DROP CONSTRAINT pur_scope_fk_27",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoice "
                "ADD CONSTRAINT pur_scope_fk_28 "
                "FOREIGN KEY (purchase_order_id, store_id, supplier_id, organization_id) "
                "REFERENCES purchases_purchaseorder (id, store_id, supplier_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoice DROP CONSTRAINT pur_scope_fk_28",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoiceline "
                "ADD CONSTRAINT pur_scope_fk_29 "
                "FOREIGN KEY (invoice_id, purchase_order_id, organization_id) "
                "REFERENCES purchases_purchaseinvoice (id, purchase_order_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoiceline DROP CONSTRAINT pur_scope_fk_29",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoiceline "
                "ADD CONSTRAINT pur_scope_fk_30 "
                "FOREIGN KEY (purchase_order_id, organization_id) "
                "REFERENCES purchases_purchaseorder (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoiceline DROP CONSTRAINT pur_scope_fk_30",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoiceline "
                "ADD CONSTRAINT pur_scope_fk_31 "
                "FOREIGN KEY (purchase_order_line_id, purchase_order_id, variant_id, organization_id) "
                "REFERENCES purchases_purchaseorderline (id, purchase_order_id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoiceline DROP CONSTRAINT pur_scope_fk_31",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoiceline "
                "ADD CONSTRAINT pur_scope_fk_32 "
                "FOREIGN KEY (receipt_line_id, purchase_order_line_id, variant_id, organization_id) "
                "REFERENCES purchases_goodsreceiptline (id, purchase_order_line_id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoiceline DROP CONSTRAINT pur_scope_fk_32",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchaseinvoiceline "
                "ADD CONSTRAINT pur_scope_fk_33 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchaseinvoiceline DROP CONSTRAINT pur_scope_fk_33",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierpayment "
                "ADD CONSTRAINT pur_scope_fk_34 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierpayment DROP CONSTRAINT pur_scope_fk_34",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierpaymentallocation "
                "ADD CONSTRAINT pur_scope_fk_35 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierpaymentallocation DROP CONSTRAINT pur_scope_fk_35",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierpaymentallocation "
                "ADD CONSTRAINT pur_scope_fk_36 "
                "FOREIGN KEY (payment_id, supplier_id, currency_code, organization_id) "
                "REFERENCES purchases_supplierpayment (id, supplier_id, currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierpaymentallocation DROP CONSTRAINT pur_scope_fk_36",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_supplierpaymentallocation "
                "ADD CONSTRAINT pur_scope_fk_37 "
                "FOREIGN KEY (invoice_id, supplier_id, currency_code, organization_id) "
                "REFERENCES purchases_purchaseinvoice (id, supplier_id, currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_supplierpaymentallocation DROP CONSTRAINT pur_scope_fk_37",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturn "
                "ADD CONSTRAINT pur_scope_fk_38 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturn DROP CONSTRAINT pur_scope_fk_38",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturn "
                "ADD CONSTRAINT pur_scope_fk_39 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturn DROP CONSTRAINT pur_scope_fk_39",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturn "
                "ADD CONSTRAINT pur_scope_fk_40 "
                "FOREIGN KEY (goods_receipt_id, store_id, supplier_id, organization_id) "
                "REFERENCES purchases_goodsreceipt (id, store_id, supplier_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturn DROP CONSTRAINT pur_scope_fk_40",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_41 "
                "FOREIGN KEY (store_id, organization_id) "
                "REFERENCES organizations_store (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_41",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_42 "
                "FOREIGN KEY (goods_receipt_id, organization_id) "
                "REFERENCES purchases_goodsreceipt (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_42",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_43 "
                "FOREIGN KEY (purchase_return_id, goods_receipt_id, store_id, organization_id) "
                "REFERENCES purchases_purchasereturn (id, goods_receipt_id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_43",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_44 "
                "FOREIGN KEY (receipt_line_id, goods_receipt_id, variant_id, organization_id) "
                "REFERENCES purchases_goodsreceiptline (id, goods_receipt_id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_44",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_45 "
                "FOREIGN KEY (variant_id, organization_id) "
                "REFERENCES catalog_productvariant (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_45",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_46 "
                "FOREIGN KEY (location_id, store_id, organization_id) "
                "REFERENCES inventory_stocklocation (id, store_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_46",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_47 "
                "FOREIGN KEY (lot_id, variant_id, organization_id) "
                "REFERENCES inventory_stocklot (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_47",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_purchasereturnline "
                "ADD CONSTRAINT pur_scope_fk_48 "
                "FOREIGN KEY (serial_item_id, variant_id, organization_id) "
                "REFERENCES inventory_serialitem (id, variant_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_purchasereturnline DROP CONSTRAINT pur_scope_fk_48",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_suppliercreditnote "
                "ADD CONSTRAINT pur_scope_fk_49 "
                "FOREIGN KEY (supplier_id, organization_id) "
                "REFERENCES purchases_supplier (id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_suppliercreditnote DROP CONSTRAINT pur_scope_fk_49",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_suppliercreditnote "
                "ADD CONSTRAINT pur_scope_fk_50 "
                "FOREIGN KEY (invoice_id, supplier_id, currency_code, organization_id) "
                "REFERENCES purchases_purchaseinvoice (id, supplier_id, currency_code, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_suppliercreditnote DROP CONSTRAINT pur_scope_fk_50",
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE purchases_suppliercreditnote "
                "ADD CONSTRAINT pur_scope_fk_51 "
                "FOREIGN KEY (purchase_return_id, supplier_id, organization_id) "
                "REFERENCES purchases_purchasereturn (id, supplier_id, organization_id) "
                "ON DELETE RESTRICT ON UPDATE RESTRICT"
            ),
            reverse_sql="ALTER TABLE purchases_suppliercreditnote DROP CONSTRAINT pur_scope_fk_51",
        ),
    ]
