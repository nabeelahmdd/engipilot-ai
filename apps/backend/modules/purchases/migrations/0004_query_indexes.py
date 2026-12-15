"""Indexes for scoped procurement history and open document queries."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("purchases", "0003_seed_purchase_permissions")]

    operations = [
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(
                fields=["organization", "supplier", "-order_date"],
                name="pur_order_supplier_date_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(
                fields=["organization", "store", "expected_delivery_date"],
                name="pur_order_open_delivery_idx",
                condition=models.Q(
                    status__in=["approved", "ordered", "partially_received"]
                ),
            ),
        ),
        migrations.AddIndex(
            model_name="goodsreceipt",
            index=models.Index(
                fields=["organization", "supplier", "-received_at"],
                name="pur_receipt_supplier_date_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="purchaseinvoice",
            index=models.Index(
                fields=["organization", "supplier", "-invoice_date"],
                name="pur_invoice_supplier_date_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="purchaseinvoice",
            index=models.Index(
                fields=["organization", "supplier", "due_date"],
                name="pur_invoice_posted_due_idx",
                condition=models.Q(status="posted"),
            ),
        ),
    ]
