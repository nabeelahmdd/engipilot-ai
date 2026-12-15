from decimal import Decimal

from django.utils import timezone

from modules.accounts.models import User
from modules.purchases.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseInvoice,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseReturn,
    Supplier,
    SupplierPayment,
)
from tests.inventory_fixtures import make_inventory


def make_purchase():
    org, store, location, variant = make_inventory()
    actor = User.objects.create_user("buyer@example.com")
    supplier = Supplier.objects.create(
        organization=org,
        name="Distributor",
        code="DIST",
        country_code="IN",
        currency_code="INR",
    )
    order = PurchaseOrder.objects.create(
        organization=org,
        store=store,
        supplier=supplier,
        reference_number="PO-001",
        order_date=timezone.localdate(),
        currency_code="INR",
    )
    line = PurchaseOrderLine.objects.create(
        organization=org,
        supplier=supplier,
        purchase_order=order,
        variant=variant,
        product_name_snapshot="Bolt",
        sku_snapshot=variant.sku,
        ordered_quantity=Decimal(100),
        conversion_factor=Decimal(1),
        base_quantity=Decimal(100),
        unit_price=Decimal(10),
        line_total=Decimal(1000),
    )
    return org, store, location, variant, actor, supplier, order, line


def make_receipt(data, reference="GRN-001"):
    org, store, location, variant, actor, supplier, order, line = data
    receipt = GoodsReceipt.objects.create(
        organization=org,
        store=store,
        supplier=supplier,
        purchase_order=order,
        reference_number=reference,
        received_at=timezone.now(),
        received_by=actor,
    )
    item = GoodsReceiptLine.objects.create(
        organization=org,
        store=store,
        purchase_order=order,
        goods_receipt=receipt,
        purchase_order_line=line,
        variant=variant,
        location=location,
        received_quantity=Decimal(50),
        accepted_quantity=Decimal(50),
        unit_cost=Decimal(10),
        landed_unit_cost=Decimal(11),
    )
    return receipt, item


def make_invoice(data, reference="INV-001"):
    org, store, _, _, _, supplier, order, _ = data
    return PurchaseInvoice.objects.create(
        organization=org,
        store=store,
        supplier=supplier,
        purchase_order=order,
        reference_number=reference,
        supplier_invoice_number=reference,
        invoice_date=timezone.localdate(),
        due_date=timezone.localdate(),
        currency_code="INR",
        subtotal=Decimal(500),
        grand_total=Decimal(500),
    )


def make_payment(data, reference="PAY-001"):
    org, _, _, _, actor, supplier, _, _ = data
    return SupplierPayment.objects.create(
        organization=org,
        supplier=supplier,
        reference_number=reference,
        payment_method="bank_transfer",
        amount=Decimal(300),
        currency_code="INR",
        payment_date=timezone.localdate(),
        recorded_by=actor,
    )


def make_return(data, receipt):
    org, store, _, _, _, supplier, _, _ = data
    return PurchaseReturn.objects.create(
        organization=org,
        store=store,
        supplier=supplier,
        goods_receipt=receipt,
        reference_number="RET-001",
        reason="Damaged goods",
    )
