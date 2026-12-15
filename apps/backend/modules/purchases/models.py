"""Procurement and supplier payable schema; no posting services."""

from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from modules.core.models import ArchivableModel, AuditedModel
from modules.inventory.validators import validate_quantity, validate_tracking
from modules.purchases.choices import (
    AllocationMethod,
    DocumentStatus,
    ExpenseType,
    OrderStatus,
    PaymentMethod,
)
from modules.purchases.validators import validate_conversion


class Supplier(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="suppliers"
    )
    name = models.CharField(max_length=255)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    legal_name = models.CharField(max_length=255, blank=True, default="")
    contact_person = models.CharField(max_length=255, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    mobile = models.CharField(max_length=16, blank=True, default="")
    website = models.URLField(max_length=500, blank=True, default="")
    tax_registration_number = models.CharField(max_length=100, blank=True, default="")
    address_line_1 = models.CharField(max_length=255, blank=True, default="")
    address_line_2 = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=255, blank=True, default="")
    state = models.CharField(max_length=255, blank=True, default="")
    postal_code = models.CharField(max_length=32, blank=True, default="")
    country_code = models.CharField(
        max_length=2, validators=[RegexValidator(r"^[A-Z]{2}$")]
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    payment_terms_days = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="pur_supplier_id_scope"
            ),
            models.UniqueConstraint(
                fields=["organization", "code"], name="pur_supplier_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_supplier_code_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_supplier_currency_valid",
            ),
        ]


class SupplierProduct(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="supplier_products",
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="products"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="supplier_products",
    )
    packaging = models.ForeignKey(
        "catalog.ProductPackaging",
        on_delete=models.PROTECT,
        related_name="supplier_products",
        null=True,
        blank=True,
    )
    supplier_product_code = models.CharField(max_length=150)
    last_purchase_price = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    lead_time_days = models.PositiveIntegerField(default=0)
    minimum_order_quantity = models.DecimalField(
        max_digits=20, decimal_places=6, default=1
    )
    is_preferred = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "supplier", "variant", "organization"],
                name="pur_supplierprod_id_scope",
            ),
            models.UniqueConstraint(
                fields=["supplier", "supplier_product_code"],
                name="pur_supplierprod_code_unique",
            ),
            models.UniqueConstraint(
                fields=["supplier", "variant", "packaging"],
                name="pur_supplierprod_pack_unique",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=models.Q(minimum_order_quantity__gt=0),
                name="pur_supplierprod_min_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(last_purchase_price__isnull=True)
                | models.Q(last_purchase_price__gte=0),
                name="pur_supplierprod_price_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_supplierprod_currency",
            ),
            models.CheckConstraint(
                condition=~models.Q(supplier_product_code=""),
                name="pur_supplierprod_code_nonempty",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.packaging is not None and not self.packaging.is_purchasable:
            raise ValidationError({"packaging": "Packaging is not purchasable."})


class PurchaseOrder(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="purchase_orders"
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="purchase_orders"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    supplier_reference = models.CharField(max_length=150, blank=True, default="")
    order_date = models.DateField()
    expected_delivery_date = models.DateField(null=True, blank=True)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    exchange_rate = models.DecimalField(max_digits=20, decimal_places=10, default=1)
    subtotal = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    discount_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    grand_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    status = models.CharField(
        max_length=24, choices=OrderStatus.choices, default=OrderStatus.DRAFT
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_purchase_orders",
        null=True,
        blank=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "supplier", "-order_date"],
                name="pur_order_supplier_date_idx",
            ),
            models.Index(
                fields=["organization", "store", "expected_delivery_date"],
                name="pur_order_open_delivery_idx",
                condition=models.Q(
                    status__in=["approved", "ordered", "partially_received"]
                ),
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["id", "store", "supplier", "organization"],
                name="pur_order_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "supplier", "organization"],
                name="pur_order_supplier_id_scope",
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"], name="pur_order_ref_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_order_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_order_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(exchange_rate__gt=0), name="pur_order_fx_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0), name="pur_order_subtotal_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__gte=0),
                name="pur_order_discount_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_total__gte=0), name="pur_order_tax_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(grand_total__gte=0), name="pur_order_grand_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__lte=models.F("subtotal")),
                name="pur_order_discount_lte_sub",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    grand_total=models.F("subtotal")
                    - models.F("discount_total")
                    + models.F("tax_total")
                ),
                name="pur_order_total_math",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=OrderStatus.values),
                name="pur_order_status",
            ),
            models.CheckConstraint(
                condition=models.Q(expected_delivery_date__isnull=True)
                | models.Q(expected_delivery_date__gte=models.F("order_date")),
                name="pur_order_dates",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(approved_by__isnull=True, approved_at__isnull=True)
                    | models.Q(approved_by__isnull=False, approved_at__isnull=False)
                ),
                name="pur_order_approval_pair",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[OrderStatus.DRAFT, OrderStatus.CANCELLED]
                )
                | models.Q(approved_at__isnull=False),
                name="pur_order_approval_state",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="pur_scope_purchaseorder_16"
            ),
        ]


class PurchaseOrderLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_order_lines",
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="purchase_order_lines"
    )
    purchase_order = models.ForeignKey(
        "PurchaseOrder", on_delete=models.PROTECT, related_name="lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="purchase_order_lines",
    )
    packaging = models.ForeignKey(
        "catalog.ProductPackaging",
        on_delete=models.PROTECT,
        related_name="purchase_order_lines",
        null=True,
        blank=True,
    )
    supplier_product = models.ForeignKey(
        "SupplierProduct",
        on_delete=models.PROTECT,
        related_name="order_lines",
        null=True,
        blank=True,
    )
    product_name_snapshot = models.CharField(max_length=255)
    sku_snapshot = models.CharField(max_length=100)
    ordered_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    conversion_factor = models.DecimalField(max_digits=20, decimal_places=6)
    base_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    unit_price = models.DecimalField(max_digits=20, decimal_places=6)
    discount_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_rate = models.DecimalField(max_digits=9, decimal_places=6, default=0)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    line_total = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "purchase_order", "variant", "organization"],
                name="pur_orderline_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "supplier", "variant", "organization"],
                name="pur_orderline_supplier_id_scope",
            ),
            models.CheckConstraint(
                condition=models.Q(ordered_quantity__gt=0), name="pur_orderline_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(conversion_factor__gt=0), name="pur_orderline_factor"
            ),
            models.CheckConstraint(
                condition=models.Q(base_quantity__gt=0), name="pur_orderline_base"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    base_quantity=models.F("ordered_quantity")
                    * models.F("conversion_factor")
                ),
                name="pur_orderline_conversion",
            ),
            models.CheckConstraint(
                condition=models.Q(packaging__isnull=False)
                | models.Q(conversion_factor=1),
                name="pur_orderline_unit_factor",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="pur_orderline_unit_price_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_amount__gte=0),
                name="pur_orderline_discount_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__gte=0), name="pur_orderline_tax_rate_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(tax_amount__gte=0),
                name="pur_orderline_tax_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(line_total__gte=0),
                name="pur_orderline_line_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__lte=100), name="pur_orderline_tax_rate_max"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_conversion(
                self.variant,
                self.ordered_quantity,
                self.conversion_factor,
                self.base_quantity,
            )
        if self.packaging is not None and not self.packaging.is_purchasable:
            raise ValidationError({"packaging": "Packaging is not purchasable."})


class GoodsReceipt(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="goods_receipts",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="goods_receipts"
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="goods_receipts"
    )
    purchase_order = models.ForeignKey(
        "PurchaseOrder", on_delete=models.PROTECT, related_name="receipts"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    delivery_reference = models.CharField(max_length=150, blank=True, default="")
    received_at = models.DateTimeField()
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="received_purchase_goods",
    )
    status = models.CharField(
        max_length=24, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT
    )
    operation_id = models.UUIDField(default=uuid4)
    posted_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "supplier", "-received_at"],
                name="pur_receipt_supplier_date_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["id", "store", "supplier", "purchase_order", "organization"],
                name="pur_receipt_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "purchase_order", "organization"],
                name="pur_receipt_store_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "supplier", "organization"],
                name="pur_receipt_supplier_id_scope",
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="pur_receipt_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_receipt_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=DocumentStatus.values),
                name="pur_receipt_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=DocumentStatus.POSTED, posted_at__isnull=False)
                    | (
                        ~models.Q(status=DocumentStatus.POSTED)
                        & models.Q(posted_at__isnull=True)
                    )
                ),
                name="pur_receipt_posted_state",
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"],
                name="pur_receipt_operation_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(posted_at__isnull=True)
                | models.Q(posted_at__gte=models.F("received_at")),
                name="pur_receipt_post_time",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "supplier", "organization"],
                name="pur_receipt_return_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="pur_scope_goodsreceipt_10"
            ),
        ]


class GoodsReceiptLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
    )
    purchase_order = models.ForeignKey(
        "PurchaseOrder", on_delete=models.PROTECT, related_name="receipt_lines"
    )
    goods_receipt = models.ForeignKey(
        "GoodsReceipt", on_delete=models.PROTECT, related_name="lines"
    )
    purchase_order_line = models.ForeignKey(
        "PurchaseOrderLine", on_delete=models.PROTECT, related_name="receipt_lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
    )
    location = models.ForeignKey(
        "inventory.StockLocation",
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
    )
    lot = models.ForeignKey(
        "inventory.StockLot",
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "inventory.SerialItem",
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
        null=True,
        blank=True,
    )
    received_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    rejected_quantity = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    accepted_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=6)
    landed_unit_cost = models.DecimalField(max_digits=20, decimal_places=6)
    rejection_reason = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "goods_receipt", "variant", "organization"],
                name="pur_receiptline_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "purchase_order_line", "variant", "organization"],
                name="pur_receiptline_order_id_scope",
            ),
            models.CheckConstraint(
                condition=models.Q(received_quantity__gt=0), name="pur_receiptline_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(rejected_quantity__gte=0),
                name="pur_receiptline_rejected",
            ),
            models.CheckConstraint(
                condition=models.Q(accepted_quantity__gte=0),
                name="pur_receiptline_accepted",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost__gte=0), name="pur_receiptline_cost"
            ),
            models.CheckConstraint(
                condition=models.Q(landed_unit_cost__gte=models.F("unit_cost")),
                name="pur_receiptline_landed",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    received_quantity=models.F("accepted_quantity")
                    + models.F("rejected_quantity")
                ),
                name="pur_receiptline_qty_math",
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="pur_receiptline_lot_or_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True)
                | models.Q(received_quantity=1),
                name="pur_receiptline_serial_one",
            ),
            models.UniqueConstraint(
                fields=["goods_receipt", "serial_item"],
                name="pur_receiptline_serial_unique",
                condition=models.Q(serial_item__isnull=False),
            ),
            models.UniqueConstraint(
                fields=["id", "goods_receipt", "organization"],
                name="pur_receiptline_receipt_id_scope",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(
                self.variant,
                self.received_quantity,
                self.accepted_quantity,
                self.rejected_quantity,
            )
        if self.rejected_quantity and not self.rejection_reason.strip():
            raise ValidationError({"rejection_reason": "Rejection reason is required."})


class PurchaseExpense(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_expenses",
    )
    goods_receipt = models.ForeignKey(
        "GoodsReceipt", on_delete=models.PROTECT, related_name="expenses"
    )
    expense_type = models.CharField(max_length=24, choices=ExpenseType.choices)
    description = models.TextField(blank=True, default="")
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    allocation_method = models.CharField(
        max_length=24, choices=AllocationMethod.choices
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "goods_receipt", "organization"],
                name="pur_expense_id_scope",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="pur_expense_amount"
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_expense_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(expense_type__in=ExpenseType.values),
                name="pur_expense_type",
            ),
            models.CheckConstraint(
                condition=models.Q(allocation_method__in=AllocationMethod.values),
                name="pur_expense_method",
            ),
        ]


class PurchaseExpenseAllocation(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_expense_allocations",
    )
    goods_receipt = models.ForeignKey(
        "GoodsReceipt", on_delete=models.PROTECT, related_name="expense_allocations"
    )
    expense = models.ForeignKey(
        "PurchaseExpense", on_delete=models.PROTECT, related_name="allocations"
    )
    receipt_line = models.ForeignKey(
        "GoodsReceiptLine", on_delete=models.PROTECT, related_name="expense_allocations"
    )
    allocated_amount = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["expense", "receipt_line"], name="pur_expense_alloc_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(allocated_amount__gt=0),
                name="pur_expense_alloc_positive",
            ),
        ]


class PurchaseInvoice(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_invoices",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="purchase_invoices",
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="purchase_invoices"
    )
    purchase_order = models.ForeignKey(
        "PurchaseOrder", on_delete=models.PROTECT, related_name="invoices"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    supplier_invoice_number = models.CharField(max_length=150)
    invoice_date = models.DateField()
    due_date = models.DateField()
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    exchange_rate = models.DecimalField(max_digits=20, decimal_places=10, default=1)
    subtotal = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    discount_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    grand_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    status = models.CharField(
        max_length=24, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    document_storage_key = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "supplier", "-invoice_date"],
                name="pur_invoice_supplier_date_idx",
            ),
            models.Index(
                fields=["organization", "supplier", "due_date"],
                name="pur_invoice_posted_due_idx",
                condition=models.Q(status="posted"),
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["id", "purchase_order", "organization"],
                name="pur_invoice_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "supplier", "currency_code", "organization"],
                name="pur_invoice_settle_id_scope",
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="pur_invoice_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_invoice_ref_valid",
            ),
            models.UniqueConstraint(
                fields=["supplier", "supplier_invoice_number"],
                name="pur_invoice_supplier_number",
            ),
            models.CheckConstraint(
                condition=~models.Q(supplier_invoice_number=""),
                name="pur_invoice_number_nonempty",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_invoice_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(exchange_rate__gt=0), name="pur_invoice_fx"
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0), name="pur_invoice_subtotal_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__gte=0),
                name="pur_invoice_discount_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_total__gte=0), name="pur_invoice_tax_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(grand_total__gte=0),
                name="pur_invoice_grand_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__lte=models.F("subtotal")),
                name="pur_invoice_discount_lte_sub",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    grand_total=models.F("subtotal")
                    - models.F("discount_total")
                    + models.F("tax_total")
                ),
                name="pur_invoice_total_math",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=DocumentStatus.values),
                name="pur_invoice_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=DocumentStatus.POSTED, posted_at__isnull=False)
                    | (
                        ~models.Q(status=DocumentStatus.POSTED)
                        & models.Q(posted_at__isnull=True)
                    )
                ),
                name="pur_invoice_posted_state",
            ),
            models.CheckConstraint(
                condition=models.Q(due_date__gte=models.F("invoice_date")),
                name="pur_invoice_due_date",
            ),
        ]


class PurchaseInvoiceLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_invoice_lines",
    )
    invoice = models.ForeignKey(
        "PurchaseInvoice", on_delete=models.PROTECT, related_name="lines"
    )
    purchase_order = models.ForeignKey(
        "PurchaseOrder", on_delete=models.PROTECT, related_name="invoice_lines"
    )
    purchase_order_line = models.ForeignKey(
        "PurchaseOrderLine", on_delete=models.PROTECT, related_name="invoice_lines"
    )
    receipt_line = models.ForeignKey(
        "GoodsReceiptLine",
        on_delete=models.PROTECT,
        related_name="invoice_lines",
        null=True,
        blank=True,
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="purchase_invoice_lines",
    )
    invoiced_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    unit_price = models.DecimalField(max_digits=20, decimal_places=6)
    discount_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_rate = models.DecimalField(max_digits=9, decimal_places=6, default=0)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    line_total = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(invoiced_quantity__gt=0), name="pur_invoiceline_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="pur_invoiceline_unit_price_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_amount__gte=0),
                name="pur_invoiceline_discount_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__gte=0), name="pur_invoiceline_tax_rate_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(tax_amount__gte=0),
                name="pur_invoiceline_tax_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(line_total__gte=0),
                name="pur_invoiceline_line_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__lte=100),
                name="pur_invoiceline_tax_rate_max",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_quantity(self.variant, self.invoiced_quantity)


class SupplierPayment(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="supplier_payments",
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="payments"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    payment_method = models.CharField(max_length=24, choices=PaymentMethod.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    payment_date = models.DateField()
    transaction_reference = models.CharField(max_length=150, blank=True, default="")
    status = models.CharField(
        max_length=24, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_supplier_payments",
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "supplier", "currency_code", "organization"],
                name="pur_payment_id_scope",
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="pur_payment_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_payment_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="pur_payment_amount"
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_payment_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(payment_method__in=PaymentMethod.values),
                name="pur_payment_method",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=DocumentStatus.values),
                name="pur_payment_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=DocumentStatus.POSTED, posted_at__isnull=False)
                    | (
                        ~models.Q(status=DocumentStatus.POSTED)
                        & models.Q(posted_at__isnull=True)
                    )
                ),
                name="pur_payment_posted_state",
            ),
        ]


class SupplierPaymentAllocation(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="supplier_payment_allocations",
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="payment_allocations"
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    payment = models.ForeignKey(
        "SupplierPayment", on_delete=models.PROTECT, related_name="allocations"
    )
    invoice = models.ForeignKey(
        "PurchaseInvoice", on_delete=models.PROTECT, related_name="payment_allocations"
    )
    allocated_amount = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["payment", "invoice"], name="pur_payment_alloc_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(allocated_amount__gt=0),
                name="pur_payment_alloc_amount",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_payment_alloc_currency",
            ),
        ]


class PurchaseReturn(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_returns",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="purchase_returns"
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="purchase_returns"
    )
    goods_receipt = models.ForeignKey(
        "GoodsReceipt", on_delete=models.PROTECT, related_name="returns"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    reason = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=24, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT
    )
    operation_id = models.UUIDField(default=uuid4)
    posted_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_purchase_returns",
        null=True,
        blank=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "goods_receipt", "store", "organization"],
                name="pur_return_id_scope",
            ),
            models.UniqueConstraint(
                fields=["id", "supplier", "organization"],
                name="pur_return_supplier_id_scope",
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="pur_return_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_return_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=DocumentStatus.values),
                name="pur_return_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=DocumentStatus.POSTED, posted_at__isnull=False)
                    | (
                        ~models.Q(status=DocumentStatus.POSTED)
                        & models.Q(posted_at__isnull=True)
                    )
                ),
                name="pur_return_posted_state",
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"],
                name="pur_return_operation_unique",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(approved_by__isnull=True, approved_at__isnull=True)
                    | models.Q(approved_by__isnull=False, approved_at__isnull=False)
                ),
                name="pur_return_approval_pair",
            ),
            models.CheckConstraint(
                condition=~models.Q(status=DocumentStatus.POSTED)
                | models.Q(
                    approved_at__isnull=False, posted_at__gte=models.F("approved_at")
                ),
                name="pur_return_post_approval",
            ),
        ]


class PurchaseReturnLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
    )
    goods_receipt = models.ForeignKey(
        "GoodsReceipt", on_delete=models.PROTECT, related_name="return_lines"
    )
    purchase_return = models.ForeignKey(
        "PurchaseReturn", on_delete=models.PROTECT, related_name="lines"
    )
    receipt_line = models.ForeignKey(
        "GoodsReceiptLine", on_delete=models.PROTECT, related_name="return_lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
    )
    location = models.ForeignKey(
        "inventory.StockLocation",
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
    )
    lot = models.ForeignKey(
        "inventory.StockLot",
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "inventory.SerialItem",
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
        null=True,
        blank=True,
    )
    return_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    credit_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(return_quantity__gt=0), name="pur_returnline_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(credit_amount__gte=0), name="pur_returnline_credit"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost__gte=0), name="pur_returnline_cost"
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="pur_returnline_lot_or_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True)
                | models.Q(return_quantity=1),
                name="pur_returnline_serial_one",
            ),
            models.UniqueConstraint(
                fields=["purchase_return", "serial_item"],
                name="pur_returnline_serial_unique",
                condition=models.Q(serial_item__isnull=False),
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(self.variant, self.return_quantity)
        if self.receipt_line_id:
            if (
                self.lot_id != self.receipt_line.lot_id
                or self.serial_item_id != self.receipt_line.serial_item_id
            ):
                raise ValidationError("Return must match original lot or serial.")
            if self.return_quantity > self.receipt_line.accepted_quantity:
                raise ValidationError("Return exceeds accepted quantity.")


class SupplierCreditNote(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="supplier_credit_notes",
    )
    supplier = models.ForeignKey(
        "Supplier", on_delete=models.PROTECT, related_name="credit_notes"
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    invoice = models.ForeignKey(
        "PurchaseInvoice", on_delete=models.PROTECT, related_name="credit_notes"
    )
    purchase_return = models.ForeignKey(
        "PurchaseReturn",
        on_delete=models.PROTECT,
        related_name="credit_notes",
        null=True,
        blank=True,
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    supplier_credit_number = models.CharField(max_length=150)
    issued_date = models.DateField()
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    status = models.CharField(
        max_length=24, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="pur_credit_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="pur_credit_ref_valid",
            ),
            models.UniqueConstraint(
                fields=["supplier", "supplier_credit_number"],
                name="pur_credit_supplier_number",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="pur_credit_amount"
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="pur_credit_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=DocumentStatus.values),
                name="pur_credit_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=DocumentStatus.POSTED, posted_at__isnull=False)
                    | (
                        ~models.Q(status=DocumentStatus.POSTED)
                        & models.Q(posted_at__isnull=True)
                    )
                ),
                name="pur_credit_posted_state",
            ),
            models.CheckConstraint(
                condition=~models.Q(supplier_credit_number=""),
                name="pur_credit_number_nonempty",
            ),
        ]
