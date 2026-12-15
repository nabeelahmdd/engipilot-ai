"""Sales and POS record schema. Checkout services are intentionally deferred."""

from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from modules.core.models import ArchivableModel, AuditedModel
from modules.inventory.validators import validate_quantity, validate_tracking
from modules.sales.choices import (
    CashDirection,
    PaymentMethod,
    PaymentStatus,
    ReturnDisposition,
    ReturnStatus,
    SaleChannel,
    SaleStatus,
    SessionStatus,
)
from modules.sales.validators import validate_sale_conversion


class Customer(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sales_customers",
    )
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, default="")
    mobile = models.CharField(
        max_length=16,
        blank=True,
        default="",
        validators=[RegexValidator(r"^\+[1-9][0-9]{1,14}$")],
    )
    tax_registration_number = models.CharField(max_length=100, blank=True, default="")
    address_line_1 = models.CharField(max_length=255, blank=True, default="")
    address_line_2 = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=255, blank=True, default="")
    state = models.CharField(max_length=255, blank=True, default="")
    postal_code = models.CharField(max_length=32, blank=True, default="")
    country_code = models.CharField(
        max_length=2, validators=[RegexValidator(r"^[A-Z]{2}$")]
    )
    credit_enabled = models.BooleanField(default=False)
    credit_limit = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    payment_terms_days = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"], name="sal_customer_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="sal_customer_code_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(credit_limit__gte=0), name="sal_customer_credit_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(credit_enabled=True) | models.Q(credit_limit=0),
                name="sal_customer_credit_disabled",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="sal_scope_customer_4"
            ),
        ]


class POSRegister(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="pos_registers",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="pos_registers"
    )
    default_stock_location = models.ForeignKey(
        "inventory.StockLocation",
        on_delete=models.PROTECT,
        related_name="pos_registers",
    )
    name = models.CharField(max_length=100)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["store", "code"], name="sal_register_code_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="sal_register_code_valid",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "organization"], name="sal_scope_posregister_2"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.default_stock_location_id
            and not self.default_stock_location.is_sellable
        ):
            raise ValidationError(
                {"default_stock_location": "Location must be sellable."}
            )


class POSSession(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="pos_sessions",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="pos_sessions"
    )
    register = models.ForeignKey(
        "POSRegister", on_delete=models.PROTECT, related_name="sessions"
    )
    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pos_sessions"
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    status = models.CharField(
        max_length=24, choices=SessionStatus.choices, default=SessionStatus.OPEN
    )
    opened_at = models.DateTimeField()
    closed_at = models.DateTimeField(null=True, blank=True)
    opening_cash = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    expected_closing_cash = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    actual_closing_cash = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    closing_notes = models.TextField(blank=True, default="")
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="closed_pos_sessions",
        null=True,
        blank=True,
    )

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "store", "cashier", "-opened_at"],
                name="sal_session_cashier_date_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=SessionStatus.values),
                name="sal_session_status",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="sal_session_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(opening_cash__gte=0), name="sal_session_open_cash_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(actual_closing_cash__isnull=True)
                | models.Q(actual_closing_cash__gte=0),
                name="sal_session_actual_cash_nn",
            ),
            models.UniqueConstraint(
                fields=["register"],
                name="sal_session_one_open",
                condition=models.Q(status=SessionStatus.OPEN),
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status=SessionStatus.OPEN,
                    closed_at__isnull=True,
                    closed_by__isnull=True,
                    expected_closing_cash__isnull=True,
                    actual_closing_cash__isnull=True,
                )
                | models.Q(
                    status=SessionStatus.CLOSED,
                    closed_at__isnull=False,
                    closed_by__isnull=False,
                    expected_closing_cash__isnull=False,
                    actual_closing_cash__isnull=False,
                ),
                name="sal_session_close_state",
            ),
            models.CheckConstraint(
                condition=models.Q(closed_at__isnull=True)
                | models.Q(closed_at__gte=models.F("opened_at")),
                name="sal_session_close_time",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "currency_code", "organization"],
                name="sal_scope_possession_7",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "cashier", "currency_code", "organization"],
                name="sal_scope_possession_8",
            ),
        ]


class CashMovement(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="pos_cash_movements",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="pos_cash_movements",
    )
    session = models.ForeignKey(
        "POSSession", on_delete=models.PROTECT, related_name="cash_movements"
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    direction = models.CharField(max_length=24, choices=CashDirection.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    reason = models.TextField(blank=True, default="")
    operation_id = models.UUIDField(default=uuid4)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pos_cash_movements",
    )
    occurred_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(direction__in=CashDirection.values),
                name="sal_cash_direction",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="sal_cash_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="sal_cash_amount_positive"
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"], name="sal_cash_op_unique"
            ),
            models.CheckConstraint(
                condition=~models.Q(reason=""), name="sal_cash_reason_nonempty"
            ),
        ]


class Sale(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="sales"
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="sales"
    )
    pos_session = models.ForeignKey(
        "POSSession",
        on_delete=models.PROTECT,
        related_name="sales",
        null=True,
        blank=True,
    )
    customer = models.ForeignKey(
        "Customer",
        on_delete=models.PROTECT,
        related_name="sales",
        null=True,
        blank=True,
    )
    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    invoice_number = models.CharField(max_length=100, null=True, blank=True)
    channel = models.CharField(
        max_length=24, choices=SaleChannel.choices, default=SaleChannel.POS
    )
    status = models.CharField(
        max_length=24, choices=SaleStatus.choices, default=SaleStatus.DRAFT
    )
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    subtotal = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    discount_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    rounding_adjustment = models.DecimalField(
        max_digits=20, decimal_places=6, default=0
    )
    grand_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    due_date = models.DateField(null=True, blank=True)
    operation_id = models.UUIDField(default=uuid4)
    completed_at = models.DateTimeField(null=True, blank=True)
    customer_name_snapshot = models.CharField(max_length=255, blank=True, default="")
    customer_tax_id_snapshot = models.CharField(max_length=100, blank=True, default="")
    billing_address_snapshot = models.JSONField(default=dict, blank=True)
    exchange_reference = models.UUIDField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "store", "-completed_at"],
                name="sal_store_completed_date_idx",
                condition=models.Q(status=SaleStatus.COMPLETED),
            ),
            models.Index(
                fields=["organization", "customer", "-completed_at"],
                name="sal_customer_history_idx",
            ),
            models.Index(
                fields=["organization", "customer", "due_date"],
                name="sal_customer_due_idx",
                condition=models.Q(status=SaleStatus.COMPLETED, due_date__isnull=False),
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "reference_number"], name="sal_sale_ref_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="sal_sale_ref_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"], name="sal_sale_op_unique"
            ),
            models.UniqueConstraint(
                fields=["organization", "invoice_number"],
                name="sal_invoice_number_unique",
                condition=models.Q(invoice_number__isnull=False),
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="sal_sale_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=SaleStatus.values), name="sal_sale_status"
            ),
            models.CheckConstraint(
                condition=models.Q(channel__in=SaleChannel.values),
                name="sal_sale_channel",
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0), name="sal_sale_subtotal_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__gte=0),
                name="sal_sale_discount_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_total__gte=0), name="sal_sale_tax_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(grand_total__gte=0), name="sal_sale_grand_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__lte=models.F("subtotal")),
                name="sal_sale_discount_max",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    grand_total=models.F("subtotal")
                    - models.F("discount_total")
                    + models.F("tax_total")
                    + models.F("rounding_adjustment")
                ),
                name="sal_sale_total_math",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=SaleStatus.COMPLETED, completed_at__isnull=False)
                    | (
                        ~models.Q(status=SaleStatus.COMPLETED)
                        & models.Q(completed_at__isnull=True)
                    )
                ),
                name="sal_sale_state_time",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status=SaleStatus.COMPLETED, invoice_number__isnull=False
                )
                & ~models.Q(invoice_number="")
                | (
                    ~models.Q(status=SaleStatus.COMPLETED)
                    & models.Q(invoice_number__isnull=True)
                ),
                name="sal_sale_invoice_state",
            ),
            models.CheckConstraint(
                condition=models.Q(channel=SaleChannel.POS, pos_session__isnull=False)
                | models.Q(channel=SaleChannel.MANUAL, pos_session__isnull=True),
                name="sal_sale_channel_session",
            ),
            models.CheckConstraint(
                condition=models.Q(due_date__isnull=True)
                | models.Q(customer__isnull=False),
                name="sal_sale_due_customer",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "organization"], name="sal_scope_sale_17"
            ),
            models.UniqueConstraint(
                fields=["id", "store", "currency_code", "organization"],
                name="sal_scope_sale_18",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="sal_scope_sale_19"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.organization_id
            and self.currency_code != self.organization.currency_code
        ):
            raise ValidationError(
                {"currency_code": "Use organization valuation currency."}
            )
        if self.due_date is not None and (
            self.customer is None or not self.customer.credit_enabled
        ):
            raise ValidationError(
                {"customer": "Credit requires an authorized customer."}
            )


class SaleLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sale_lines",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="sale_lines"
    )
    sale = models.ForeignKey("Sale", on_delete=models.PROTECT, related_name="lines")
    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="sale_lines"
    )
    packaging = models.ForeignKey(
        "catalog.ProductPackaging",
        on_delete=models.PROTECT,
        related_name="sale_lines",
        null=True,
        blank=True,
    )
    base_unit = models.ForeignKey(
        "catalog.UnitOfMeasure", on_delete=models.PROTECT, related_name="sale_lines"
    )
    product_name_snapshot = models.CharField(max_length=255)
    sku_snapshot = models.CharField(max_length=100)
    unit_name_snapshot = models.CharField(max_length=100)
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    conversion_factor = models.DecimalField(max_digits=20, decimal_places=6)
    base_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    unit_price = models.DecimalField(max_digits=20, decimal_places=6)
    discount_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_rate = models.DecimalField(max_digits=9, decimal_places=6, default=0)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    line_total = models.DecimalField(max_digits=20, decimal_places=6)
    cost_total_snapshot = models.DecimalField(
        max_digits=20, decimal_places=6, default=0
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="sal_line_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(conversion_factor__gt=0), name="sal_line_factor"
            ),
            models.CheckConstraint(
                condition=models.Q(base_quantity__gt=0), name="sal_line_base"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    base_quantity=models.F("quantity") * models.F("conversion_factor")
                ),
                name="sal_line_conversion",
            ),
            models.CheckConstraint(
                condition=models.Q(packaging__isnull=False)
                | models.Q(conversion_factor=1),
                name="sal_line_no_package_factor",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0), name="sal_line_unit_price_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_amount__gte=0),
                name="sal_line_discount_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__gte=0), name="sal_line_tax_rate_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(tax_amount__gte=0), name="sal_line_tax_amount_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(line_total__gte=0), name="sal_line_line_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(cost_total_snapshot__gte=0),
                name="sal_line_cost_total_snapshot_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__lte=100), name="sal_line_tax_max"
            ),
            models.UniqueConstraint(
                fields=["id", "sale", "store", "variant", "organization"],
                name="sal_scope_saleline_12",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="sal_scope_saleline_13"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_sale_conversion(
                self.variant, self.quantity, self.conversion_factor, self.base_quantity
            )
            if self.base_unit_id != self.variant.base_unit_id:
                raise ValidationError({"base_unit": "Base unit must match SKU."})
        if self.packaging is not None and not self.packaging.is_sellable:
            raise ValidationError({"packaging": "Packaging is not sellable."})


class SaleStockAllocation(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sale_stock_allocations",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="sale_stock_allocations",
    )
    sale = models.ForeignKey(
        "Sale", on_delete=models.PROTECT, related_name="stock_allocations"
    )
    sale_line = models.ForeignKey(
        "SaleLine", on_delete=models.PROTECT, related_name="stock_allocations"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="sale_stock_allocations",
    )
    location = models.ForeignKey(
        "inventory.StockLocation",
        on_delete=models.PROTECT,
        related_name="sale_stock_allocations",
    )
    lot = models.ForeignKey(
        "inventory.StockLot",
        on_delete=models.PROTECT,
        related_name="sale_stock_allocations",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "inventory.SerialItem",
        on_delete=models.PROTECT,
        related_name="sale_stock_allocations",
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    unit_cost_snapshot = models.DecimalField(max_digits=20, decimal_places=6)
    cost_total = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="sal_alloc_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost_snapshot__gte=0), name="sal_alloc_cost_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(cost_total__gte=0), name="sal_alloc_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="sal_alloc_lot_or_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True) | models.Q(quantity=1),
                name="sal_alloc_serial_one",
            ),
            models.UniqueConstraint(
                fields=["sale", "serial_item"],
                name="sal_alloc_serial_per_sale",
                condition=models.Q(serial_item__isnull=False),
            ),
            models.UniqueConstraint(
                fields=["id", "sale_line", "store", "variant", "organization"],
                name="sal_scope_salestockallocation_6",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(self.variant, self.quantity)
        if self.sale_line_id and self.quantity > self.sale_line.base_quantity:
            raise ValidationError("Allocation exceeds sale line quantity.")


class SalePayment(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sale_payments",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="sale_payments"
    )
    sale = models.ForeignKey("Sale", on_delete=models.PROTECT, related_name="payments")
    pos_session = models.ForeignKey(
        "POSSession",
        on_delete=models.PROTECT,
        related_name="payments",
        null=True,
        blank=True,
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    payment_method = models.CharField(max_length=24, choices=PaymentMethod.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    tendered_amount = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    change_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    transaction_reference = models.CharField(max_length=150, blank=True, default="")
    status = models.CharField(
        max_length=24, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    operation_id = models.UUIDField(default=uuid4)
    paid_at = models.DateTimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_sale_payments",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="sal_payment_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="sal_payment_ref_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"], name="sal_payment_op_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="sal_payment_amount"
            ),
            models.CheckConstraint(
                condition=models.Q(change_amount__gte=0), name="sal_payment_change_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="sal_payment_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(payment_method__in=PaymentMethod.values),
                name="sal_payment_method",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=PaymentStatus.values),
                name="sal_payment_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=PaymentStatus.POSTED, paid_at__isnull=False)
                    | (
                        ~models.Q(status=PaymentStatus.POSTED)
                        & models.Q(paid_at__isnull=True)
                    )
                ),
                name="sal_payment_state_time",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    payment_method=PaymentMethod.CASH,
                    tendered_amount__isnull=False,
                    tendered_amount=models.F("amount") + models.F("change_amount"),
                )
                | (
                    ~models.Q(payment_method=PaymentMethod.CASH)
                    & models.Q(tendered_amount__isnull=True, change_amount=0)
                ),
                name="sal_payment_cash_math",
            ),
            models.UniqueConstraint(
                fields=["id", "sale", "store", "currency_code", "organization"],
                name="sal_scope_salepayment_10",
            ),
        ]


class SaleReturn(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sale_returns",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="sale_returns"
    )
    original_sale = models.ForeignKey(
        "Sale", on_delete=models.PROTECT, related_name="returns"
    )
    pos_session = models.ForeignKey(
        "POSSession",
        on_delete=models.PROTECT,
        related_name="sale_returns",
        null=True,
        blank=True,
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    credit_note_number = models.CharField(max_length=100, null=True, blank=True)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    reason = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=24, choices=ReturnStatus.choices, default=ReturnStatus.DRAFT
    )
    subtotal = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    discount_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    rounding_adjustment = models.DecimalField(
        max_digits=20, decimal_places=6, default=0
    )
    grand_total = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    operation_id = models.UUIDField(default=uuid4)
    exchange_reference = models.UUIDField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_sale_returns",
        null=True,
        blank=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "store", "-posted_at"],
                name="sal_return_store_date_idx",
            ),
            models.Index(
                fields=["organization", "original_sale", "-posted_at"],
                name="sal_return_original_date_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="sal_return_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="sal_return_ref_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"], name="sal_return_op_unique"
            ),
            models.UniqueConstraint(
                fields=["organization", "credit_note_number"],
                name="sal_credit_note_unique",
                condition=models.Q(credit_note_number__isnull=False),
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="sal_return_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ReturnStatus.values),
                name="sal_return_status",
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0), name="sal_return_subtotal_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__gte=0),
                name="sal_return_discount_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_total__gte=0), name="sal_return_tax_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(grand_total__gte=0), name="sal_return_grand_total_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__lte=models.F("subtotal")),
                name="sal_return_discount_max",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    grand_total=models.F("subtotal")
                    - models.F("discount_total")
                    + models.F("tax_total")
                    + models.F("rounding_adjustment")
                ),
                name="sal_return_total_math",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=ReturnStatus.POSTED, posted_at__isnull=False)
                    | (
                        ~models.Q(status=ReturnStatus.POSTED)
                        & models.Q(posted_at__isnull=True)
                    )
                ),
                name="sal_return_state_time",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status=ReturnStatus.POSTED, credit_note_number__isnull=False
                )
                & ~models.Q(credit_note_number="")
                | (
                    ~models.Q(status=ReturnStatus.POSTED)
                    & models.Q(credit_note_number__isnull=True)
                ),
                name="sal_return_credit_state",
            ),
            models.CheckConstraint(
                condition=models.Q(approved_by__isnull=True, approved_at__isnull=True)
                | models.Q(approved_by__isnull=False, approved_at__isnull=False),
                name="sal_return_approval_pair",
            ),
            models.CheckConstraint(
                condition=~models.Q(status=ReturnStatus.POSTED)
                | models.Q(
                    approved_at__isnull=False, posted_at__gte=models.F("approved_at")
                ),
                name="sal_return_post_approval",
            ),
            models.UniqueConstraint(
                fields=["id", "original_sale", "store", "organization"],
                name="sal_scope_salereturn_16",
            ),
            models.UniqueConstraint(
                fields=["id", "store", "organization"], name="sal_scope_salereturn_17"
            ),
            models.UniqueConstraint(
                fields=[
                    "id",
                    "original_sale",
                    "store",
                    "currency_code",
                    "organization",
                ],
                name="sal_scope_salereturn_18",
            ),
        ]


class SaleReturnLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sale_return_lines",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="sale_return_lines",
    )
    sale_return = models.ForeignKey(
        "SaleReturn", on_delete=models.PROTECT, related_name="lines"
    )
    original_sale = models.ForeignKey(
        "Sale", on_delete=models.PROTECT, related_name="return_lines"
    )
    original_sale_line = models.ForeignKey(
        "SaleLine", on_delete=models.PROTECT, related_name="return_lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="sale_return_lines",
    )
    return_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    unit_price_snapshot = models.DecimalField(max_digits=20, decimal_places=6)
    discount_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    tax_rate = models.DecimalField(max_digits=9, decimal_places=6, default=0)
    tax_amount = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    line_total = models.DecimalField(max_digits=20, decimal_places=6)
    cost_total_snapshot = models.DecimalField(
        max_digits=20, decimal_places=6, default=0
    )
    reason = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(return_quantity__gt=0), name="sal_returnline_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price_snapshot__gte=0),
                name="sal_returnline_unit_price_snapshot_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_amount__gte=0),
                name="sal_returnline_discount_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__gte=0), name="sal_returnline_tax_rate_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(tax_amount__gte=0),
                name="sal_returnline_tax_amount_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(line_total__gte=0),
                name="sal_returnline_line_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(cost_total_snapshot__gte=0),
                name="sal_returnline_cost_total_snapshot_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(tax_rate__lte=100), name="sal_returnline_tax_max"
            ),
            models.UniqueConstraint(
                fields=[
                    "id",
                    "sale_return",
                    "store",
                    "original_sale_line",
                    "variant",
                    "organization",
                ],
                name="sal_scope_salereturnline_8",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_quantity(self.variant, self.return_quantity)
        if (
            self.original_sale_line_id
            and self.return_quantity > self.original_sale_line.base_quantity
        ):
            raise ValidationError("Return exceeds original sale quantity.")


class ReturnStockAllocation(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="return_stock_allocations",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="return_stock_allocations",
    )
    sale_return = models.ForeignKey(
        "SaleReturn", on_delete=models.PROTECT, related_name="stock_allocations"
    )
    return_line = models.ForeignKey(
        "SaleReturnLine", on_delete=models.PROTECT, related_name="stock_allocations"
    )
    original_sale_line = models.ForeignKey(
        "SaleLine", on_delete=models.PROTECT, related_name="returned_stock_allocations"
    )
    original_stock_allocation = models.ForeignKey(
        "SaleStockAllocation", on_delete=models.PROTECT, related_name="returns"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="return_stock_allocations",
    )
    destination_location = models.ForeignKey(
        "inventory.StockLocation",
        on_delete=models.PROTECT,
        related_name="return_stock_allocations",
    )
    lot = models.ForeignKey(
        "inventory.StockLot",
        on_delete=models.PROTECT,
        related_name="return_stock_allocations",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "inventory.SerialItem",
        on_delete=models.PROTECT,
        related_name="return_stock_allocations",
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    disposition = models.CharField(max_length=24, choices=ReturnDisposition.choices)
    unit_cost_snapshot = models.DecimalField(max_digits=20, decimal_places=6)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="sal_retalloc_qty"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost_snapshot__gte=0),
                name="sal_retalloc_cost_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="sal_retalloc_lot_or_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True) | models.Q(quantity=1),
                name="sal_retalloc_serial_one",
            ),
            models.CheckConstraint(
                condition=models.Q(disposition__in=ReturnDisposition.values),
                name="sal_retalloc_disposition",
            ),
            models.UniqueConstraint(
                fields=["sale_return", "serial_item"],
                name="sal_retalloc_serial_unique",
                condition=models.Q(serial_item__isnull=False),
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(self.variant, self.quantity)
        if self.original_stock_allocation_id:
            original = self.original_stock_allocation
            if (
                self.lot_id != original.lot_id
                or self.serial_item_id != original.serial_item_id
            ):
                raise ValidationError("Return must match original lot or serial.")
            if self.quantity > original.quantity:
                raise ValidationError("Return exceeds original allocation.")
            if self.unit_cost_snapshot != original.unit_cost_snapshot:
                raise ValidationError("Return cost must match original allocation.")
        if self.return_line_id and self.quantity > self.return_line.return_quantity:
            raise ValidationError("Allocation exceeds return line quantity.")
        if self.destination_location_id:
            location = self.destination_location
            if (
                self.disposition == ReturnDisposition.QUARANTINE
                and location.location_type != "quarantine"
            ):
                raise ValidationError("Quarantine return requires quarantine location.")
            if (
                self.disposition == ReturnDisposition.RESTOCK
                and not location.is_sellable
            ):
                raise ValidationError("Restock requires sellable location.")


class SaleRefund(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="sale_refunds",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="sale_refunds"
    )
    sale_return = models.ForeignKey(
        "SaleReturn", on_delete=models.PROTECT, related_name="refunds"
    )
    original_sale = models.ForeignKey(
        "Sale", on_delete=models.PROTECT, related_name="refunds"
    )
    original_payment = models.ForeignKey(
        "SalePayment", on_delete=models.PROTECT, related_name="refunds"
    )
    pos_session = models.ForeignKey(
        "POSSession",
        on_delete=models.PROTECT,
        related_name="refunds",
        null=True,
        blank=True,
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    refund_method = models.CharField(max_length=24, choices=PaymentMethod.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    transaction_reference = models.CharField(max_length=150, blank=True, default="")
    status = models.CharField(
        max_length=24, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    operation_id = models.UUIDField(default=uuid4)
    refunded_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="processed_sale_refunds",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="sal_refund_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="sal_refund_ref_valid",
            ),
            models.UniqueConstraint(
                fields=["organization", "operation_id"], name="sal_refund_op_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="sal_refund_amount"
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="sal_refund_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(refund_method__in=PaymentMethod.values),
                name="sal_refund_method",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=PaymentStatus.values),
                name="sal_refund_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status=PaymentStatus.POSTED, refunded_at__isnull=False)
                    | (
                        ~models.Q(status=PaymentStatus.POSTED)
                        & models.Q(refunded_at__isnull=True)
                    )
                ),
                name="sal_refund_state_time",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.original_payment_id and self.amount > self.original_payment.amount:
            raise ValidationError("Refund exceeds original payment.")
        if self.sale_return_id and self.amount > self.sale_return.grand_total:
            raise ValidationError("Refund exceeds return amount.")
