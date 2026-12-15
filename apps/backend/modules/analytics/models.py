"""Deterministic reporting snapshots; no automatic aggregation or AI writes."""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from modules.analytics.choices import (
    InsightKind,
    InsightSeverity,
    InsightStatus,
    MovementClass,
)
from modules.analytics.validators import validate_evidence, validate_timezone_name
from modules.core.models import AuditedModel, BaseModel


class DailyStoreMetric(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="daily_store_metrics",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="daily_metrics"
    )
    business_date = models.DateField()
    timezone_name = models.CharField(max_length=64, validators=[validate_timezone_name])
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    source_cutoff = models.DateTimeField()
    computed_at = models.DateTimeField()
    calculation_version = models.PositiveIntegerField(default=1)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    sale_count = models.PositiveIntegerField(default=0)
    return_count = models.PositiveIntegerField(default=0)
    gross_sales = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    discount_total = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    return_net_revenue = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    sales_tax = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    returned_tax = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    cost_of_goods_sold = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    recovered_cost = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    payments_received = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    refunds_paid = models.DecimalField(max_digits=24, decimal_places=6, default=0)

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "-business_date"], name="ana_store_date_idx"
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "store", "business_date"],
                name="ana_store_daily_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="ana_store_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(calculation_version__gt=0), name="ana_store_version"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    period_end__gt=models.F("period_start"),
                    source_cutoff__gte=models.F("period_end"),
                    computed_at__gte=models.F("source_cutoff"),
                ),
                name="ana_store_period",
            ),
            models.CheckConstraint(
                condition=models.Q(gross_sales__gte=0), name="ana_store_gross_sales_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__gte=0),
                name="ana_store_discount_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(return_net_revenue__gte=0),
                name="ana_store_return_net_revenue_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(sales_tax__gte=0), name="ana_store_sales_tax_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(returned_tax__gte=0),
                name="ana_store_returned_tax_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(cost_of_goods_sold__gte=0),
                name="ana_store_cost_of_goods_sold_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(recovered_cost__gte=0),
                name="ana_store_recovered_cost_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__lte=models.F("gross_sales")),
                name="ana_store_discount_max",
            ),
            models.CheckConstraint(
                condition=models.Q(payments_received__gte=0),
                name="ana_store_payments_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(refunds_paid__gte=0), name="ana_store_refunds_nn"
            ),
        ]

    @property
    def net_revenue(self) -> Decimal:
        return self.gross_sales - self.discount_total - self.return_net_revenue

    @property
    def gross_profit(self) -> Decimal:
        return self.net_revenue - self.cost_of_goods_sold + self.recovered_cost


class DailySkuMetric(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="daily_sku_metrics",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="daily_sku_metrics",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="daily_metrics"
    )
    base_unit = models.ForeignKey(
        "catalog.UnitOfMeasure", on_delete=models.PROTECT, related_name="daily_metrics"
    )
    business_date = models.DateField()
    timezone_name = models.CharField(max_length=64, validators=[validate_timezone_name])
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    source_cutoff = models.DateTimeField()
    computed_at = models.DateTimeField()
    calculation_version = models.PositiveIntegerField(default=1)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    sold_quantity = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    returned_quantity = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    gross_sales = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    discount_total = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    return_net_revenue = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    sales_tax = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    returned_tax = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    cost_of_goods_sold = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    recovered_cost = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    inventory_snapshot_available = models.BooleanField(default=False)
    closing_on_hand = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    closing_reserved = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    closing_sellable = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    closing_inventory_value = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    expired_quantity = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    expiring_quantity = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    movement_class = models.CharField(
        max_length=24, choices=MovementClass.choices, default=MovementClass.UNKNOWN
    )
    last_sale_at = models.DateTimeField(null=True, blank=True)
    first_received_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "store", "variant", "-business_date"],
                name="ana_sku_history_idx",
            ),
            models.Index(
                fields=["organization", "store", "business_date", "movement_class"],
                name="ana_sku_class_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "store", "variant", "business_date"],
                name="ana_sku_daily_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="ana_sku_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(calculation_version__gt=0), name="ana_sku_version"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    period_end__gt=models.F("period_start"),
                    source_cutoff__gte=models.F("period_end"),
                    computed_at__gte=models.F("source_cutoff"),
                ),
                name="ana_sku_period",
            ),
            models.CheckConstraint(
                condition=models.Q(gross_sales__gte=0), name="ana_sku_gross_sales_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__gte=0),
                name="ana_sku_discount_total_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(return_net_revenue__gte=0),
                name="ana_sku_return_net_revenue_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(sales_tax__gte=0), name="ana_sku_sales_tax_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(returned_tax__gte=0), name="ana_sku_returned_tax_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(cost_of_goods_sold__gte=0),
                name="ana_sku_cost_of_goods_sold_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(recovered_cost__gte=0),
                name="ana_sku_recovered_cost_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(discount_total__lte=models.F("gross_sales")),
                name="ana_sku_discount_max",
            ),
            models.CheckConstraint(
                condition=models.Q(sold_quantity__gte=0), name="ana_sku_sold_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(returned_quantity__gte=0), name="ana_sku_returned_nn"
            ),
            models.CheckConstraint(
                condition=models.Q(movement_class__in=MovementClass.values),
                name="ana_sku_movement",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    inventory_snapshot_available=False,
                    closing_on_hand__isnull=True,
                    closing_reserved__isnull=True,
                    closing_sellable__isnull=True,
                    closing_inventory_value__isnull=True,
                    expired_quantity__isnull=True,
                    expiring_quantity__isnull=True,
                )
                | models.Q(
                    inventory_snapshot_available=True,
                    closing_on_hand__isnull=False,
                    closing_reserved__isnull=False,
                    closing_sellable__isnull=False,
                    closing_inventory_value__isnull=False,
                    expired_quantity__isnull=False,
                    expiring_quantity__isnull=False,
                ),
                name="ana_sku_snapshot_shape",
            ),
            models.CheckConstraint(
                condition=models.Q(closing_on_hand__isnull=True)
                | models.Q(closing_on_hand__gte=0),
                name="ana_sku_closing_on_hand_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(closing_reserved__isnull=True)
                | models.Q(closing_reserved__gte=0),
                name="ana_sku_closing_reserved_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(closing_sellable__isnull=True)
                | models.Q(closing_sellable__gte=0),
                name="ana_sku_closing_sellable_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(closing_inventory_value__isnull=True)
                | models.Q(closing_inventory_value__gte=0),
                name="ana_sku_closing_inventory_value_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(expired_quantity__isnull=True)
                | models.Q(expired_quantity__gte=0),
                name="ana_sku_expired_quantity_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(expiring_quantity__isnull=True)
                | models.Q(expiring_quantity__gte=0),
                name="ana_sku_expiring_quantity_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(inventory_snapshot_available=False)
                | models.Q(
                    closing_reserved__lte=models.F("closing_on_hand"),
                    closing_sellable__lte=models.F("closing_on_hand")
                    - models.F("closing_reserved"),
                    expired_quantity__lte=models.F("closing_on_hand")
                    - models.F("expiring_quantity"),
                ),
                name="ana_sku_stock_bounds",
            ),
            models.CheckConstraint(
                condition=models.Q(last_sale_at__isnull=True)
                | models.Q(last_sale_at__lt=models.F("period_end")),
                name="ana_sku_last_sale_time",
            ),
            models.CheckConstraint(
                condition=models.Q(first_received_at__isnull=True)
                | models.Q(first_received_at__lt=models.F("period_end")),
                name="ana_sku_first_receipt_time",
            ),
        ]

    @property
    def net_revenue(self) -> Decimal:
        return self.gross_sales - self.discount_total - self.return_net_revenue

    @property
    def gross_profit(self) -> Decimal:
        return self.net_revenue - self.cost_of_goods_sold + self.recovered_cost

    def clean(self) -> None:
        super().clean()
        if self.variant_id and self.base_unit_id != self.variant.base_unit_id:
            raise ValidationError("Base unit must match the SKU.")


class DailySupplierMetric(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="daily_supplier_metrics",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="daily_supplier_metrics",
    )
    supplier = models.ForeignKey(
        "purchases.Supplier", on_delete=models.PROTECT, related_name="daily_metrics"
    )
    business_date = models.DateField()
    timezone_name = models.CharField(max_length=64, validators=[validate_timezone_name])
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    source_cutoff = models.DateTimeField()
    computed_at = models.DateTimeField()
    calculation_version = models.PositiveIntegerField(default=1)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    ordered_count = models.PositiveIntegerField(default=0)
    receipt_count = models.PositiveIntegerField(default=0)
    received_line_count = models.PositiveIntegerField(default=0)
    rejected_line_count = models.PositiveIntegerField(default=0)
    due_order_count = models.PositiveIntegerField(default=0)
    on_time_order_count = models.PositiveIntegerField(default=0)
    late_order_count = models.PositiveIntegerField(default=0)
    ordered_value = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    accepted_receipt_value = models.DecimalField(
        max_digits=24, decimal_places=6, default=0
    )

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "supplier", "-business_date"],
                name="ana_supplier_history_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "store", "supplier", "business_date"],
                name="ana_supplier_daily_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="ana_supplier_currency",
            ),
            models.CheckConstraint(
                condition=models.Q(calculation_version__gt=0),
                name="ana_supplier_version",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    period_end__gt=models.F("period_start"),
                    source_cutoff__gte=models.F("period_end"),
                    computed_at__gte=models.F("source_cutoff"),
                ),
                name="ana_supplier_period",
            ),
            models.CheckConstraint(
                condition=models.Q(ordered_value__gte=0),
                name="ana_supplier_order_value_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(accepted_receipt_value__gte=0),
                name="ana_supplier_receipt_value_nn",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    rejected_line_count__lte=models.F("received_line_count")
                ),
                name="ana_supplier_rejected_max",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    due_order_count=models.F("on_time_order_count")
                    + models.F("late_order_count")
                ),
                name="ana_supplier_due_counts",
            ),
        ]


class AnalyticsRuleConfig(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="analytics_rules",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="analytics_rules",
        null=True,
        blank=True,
    )
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    lookback_days = models.PositiveIntegerField(default=30)
    fast_min_selling_days = models.PositiveIntegerField(default=15)
    slow_after_days = models.PositiveIntegerField(default=30)
    dead_after_days = models.PositiveIntegerField(default=90)
    expiry_warning_days = models.PositiveIntegerField(default=30)
    replenishment_lookback_days = models.PositiveIntegerField(default=30)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "store", "version"],
                name="ana_rule_version_unique",
                nulls_distinct=False,
            ),
            models.UniqueConstraint(
                fields=["organization", "store"],
                name="ana_rule_active_unique",
                condition=models.Q(is_active=True),
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=models.Q(version__gt=0), name="ana_rule_version_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(lookback_days__gt=0),
                name="ana_rule_lookback_days_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(fast_min_selling_days__gt=0),
                name="ana_rule_fast_min_selling_days_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(slow_after_days__gt=0),
                name="ana_rule_slow_after_days_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(dead_after_days__gt=0),
                name="ana_rule_dead_after_days_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(expiry_warning_days__gt=0),
                name="ana_rule_expiry_warning_days_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(replenishment_lookback_days__gt=0),
                name="ana_rule_replenishment_lookback_days_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    fast_min_selling_days__lte=models.F("lookback_days"),
                    dead_after_days__gt=models.F("slow_after_days"),
                ),
                name="ana_rule_thresholds",
            ),
            models.UniqueConstraint(
                fields=["id", "organization"], name="ana_rule_id_org"
            ),
        ]


class InsightSnapshot(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="analytics_insights",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="analytics_insights",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="analytics_insights",
        null=True,
        blank=True,
    )
    supplier = models.ForeignKey(
        "purchases.Supplier",
        on_delete=models.PROTECT,
        related_name="analytics_insights",
        null=True,
        blank=True,
    )
    lot = models.ForeignKey(
        "inventory.StockLot",
        on_delete=models.PROTECT,
        related_name="analytics_insights",
        null=True,
        blank=True,
    )
    rule_config = models.ForeignKey(
        "AnalyticsRuleConfig", on_delete=models.PROTECT, related_name="insights"
    )
    kind = models.CharField(max_length=24, choices=InsightKind.choices)
    severity = models.CharField(
        max_length=24, choices=InsightSeverity.choices, default=InsightSeverity.INFO
    )
    status = models.CharField(
        max_length=24, choices=InsightStatus.choices, default=InsightStatus.OPEN
    )
    as_of_date = models.DateField()
    computed_at = models.DateTimeField()
    dedupe_key = models.CharField(
        max_length=64, validators=[RegexValidator(r"^[0-9a-f]{64}$")]
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    evidence = models.JSONField(
        default=dict, blank=True, validators=[validate_evidence]
    )
    recommendation = models.JSONField(
        default=dict, blank=True, validators=[validate_evidence]
    )
    suggested_quantity = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="resolved_analytics_insights",
        null=True,
        blank=True,
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["organization", "store", "status", "-as_of_date"],
                name="ana_insight_open_idx",
            ),
            models.Index(
                fields=["organization", "variant", "-as_of_date"],
                name="ana_insight_variant_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "store", "as_of_date", "dedupe_key"],
                name="ana_insight_daily_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(kind__in=InsightKind.values), name="ana_insight_kind"
            ),
            models.CheckConstraint(
                condition=models.Q(severity__in=InsightSeverity.values),
                name="ana_insight_severity",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=InsightStatus.values),
                name="ana_insight_status",
            ),
            models.CheckConstraint(
                condition=models.Q(dedupe_key__regex=r"^[0-9a-f]{64}$"),
                name="ana_insight_digest",
            ),
            models.CheckConstraint(
                condition=models.Q(variant__isnull=True)
                | models.Q(supplier__isnull=True),
                name="ana_insight_subject",
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True) | models.Q(variant__isnull=False),
                name="ana_insight_lot_variant",
            ),
            models.CheckConstraint(
                condition=models.Q(suggested_quantity__isnull=True)
                | models.Q(
                    kind=InsightKind.REPLENISHMENT,
                    variant__isnull=False,
                    suggested_quantity__gt=0,
                ),
                name="ana_insight_replenish_qty",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[InsightStatus.RESOLVED, InsightStatus.DISMISSED],
                    resolved_at__isnull=False,
                    resolved_by__isnull=False,
                    resolved_at__gte=models.F("computed_at"),
                )
                | (
                    models.Q(
                        status__in=[InsightStatus.OPEN, InsightStatus.ACKNOWLEDGED],
                        resolved_at__isnull=True,
                        resolved_by__isnull=True,
                    )
                ),
                name="ana_insight_resolution",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.rule_config_id and self.rule_config.store_id not in (
            None,
            self.store_id,
        ):
            raise ValidationError("Rule must belong to this store or organization.")
        if self.kind == InsightKind.SUPPLIER_DELAY and not self.supplier_id:
            raise ValidationError("Supplier delay requires supplier.")
        if (
            self.kind
            in {
                InsightKind.FAST_MOVING,
                InsightKind.SLOW_MOVING,
                InsightKind.DEAD_STOCK,
                InsightKind.STOCKOUT,
                InsightKind.REPLENISHMENT,
                InsightKind.EXPIRING,
                InsightKind.EXPIRED,
            }
            and not self.variant_id
        ):
            raise ValidationError("Stock insight requires SKU.")
