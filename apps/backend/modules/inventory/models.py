"""Universal inventory schema. Posting services are intentionally deferred."""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Trim
from django.utils import timezone

from modules.catalog.choices import TrackingMode, UnitDimension
from modules.core.models import ArchivableModel, AuditedModel, BaseModel
from modules.inventory.choices import (
    AdjustmentReason,
    AdjustmentStatus,
    CountStatus,
    LocationType,
    LotStatus,
    MovementType,
    SerialStatus,
    TransferStatus,
)
from modules.inventory.validators import validate_quantity, validate_tracking


class StockLocation(ArchivableModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_locations",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="stock_locations"
    )
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, related_name="children", null=True, blank=True
    )
    name = models.CharField(max_length=255)
    code = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    location_type = models.CharField(
        max_length=24, choices=LocationType.choices, default=LocationType.STORAGE
    )
    is_sellable = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="inv_loc_id_org"
            ),
            models.UniqueConstraint(
                fields=["id", "store", "organization"], name="inv_loc_id_store_org"
            ),
            models.UniqueConstraint(
                fields=["store", "code"], name="inv_loc_code_unique"
            ),
            models.UniqueConstraint(
                fields=["store"],
                name="inv_loc_default_unique",
                condition=models.Q(is_default=True),
            ),
            models.CheckConstraint(
                condition=models.Q(code__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="inv_loc_code_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(location_type__in=LocationType.values),
                name="inv_loc_type_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(parent_id=models.F("id")), name="inv_loc_not_self"
            ),
            models.CheckConstraint(
                condition=models.Q(is_sellable=False)
                | models.Q(location_type__in=["storage", "sales"]),
                name="inv_loc_restricted_sale",
            ),
            models.CheckConstraint(
                condition=models.Q(is_default=False)
                | models.Q(is_active=True, is_sellable=True, archived_at__isnull=True),
                name="inv_loc_default_eligible",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        seen = {self.pk} if self.pk else set()
        parent_id = self.parent_id
        depth = 0
        while parent_id is not None:
            if parent_id in seen or depth >= 32:
                raise ValidationError({"parent": "Invalid location hierarchy."})
            seen.add(parent_id)
            parent = (
                StockLocation.objects.filter(
                    pk=parent_id,
                    store_id=self.store_id,
                    organization_id=self.organization_id,
                )
                .values("parent_id")
                .first()
            )
            if parent is None:
                raise ValidationError({"parent": "Location scope mismatch."})
            parent_id = parent["parent_id"]
            depth += 1

    def __str__(self) -> str:
        return self.name


class StockLot(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_lots",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="stock_lots"
    )
    lot_number = models.CharField(max_length=150)
    manufactured_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=24, choices=LotStatus.choices, default=LotStatus.AVAILABLE
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "variant", "organization"], name="inv_lot_id_var_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "variant", "lot_number"],
                name="inv_lot_number_unique",
            ),
            models.CheckConstraint(
                condition=~models.Q(lot_number="")
                & models.Q(lot_number=Trim("lot_number")),
                name="inv_lot_number_nonempty",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=LotStatus.values),
                name="inv_lot_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(manufactured_on__isnull=True)
                | models.Q(expires_on__isnull=True)
                | models.Q(expires_on__gte=models.F("manufactured_on")),
                name="inv_lot_dates_valid",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id and self.variant.tracking_mode != TrackingMode.LOT:
            raise ValidationError({"variant": "Lot tracking is required."})

    def __str__(self) -> str:
        return self.lot_number


class SerialItem(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="serial_items",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="serial_items"
    )
    current_location = models.ForeignKey(
        "StockLocation",
        on_delete=models.PROTECT,
        related_name="serial_items",
        null=True,
        blank=True,
    )
    serial_number = models.CharField(max_length=150)
    imei = models.CharField(
        max_length=15,
        null=True,
        blank=True,
        validators=[RegexValidator(r"^[0-9]{15}$")],
    )
    status = models.CharField(
        max_length=24, choices=SerialStatus.choices, default=SerialStatus.AVAILABLE
    )
    acquisition_cost = models.DecimalField(max_digits=20, decimal_places=6)
    measured_weight = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    weight_unit = models.ForeignKey(
        "catalog.UnitOfMeasure",
        on_delete=models.PROTECT,
        related_name="serial_weights",
        null=True,
        blank=True,
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "variant", "organization"], name="inv_serial_id_var_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "variant", "serial_number"],
                name="inv_serial_number_unique",
            ),
            models.UniqueConstraint(
                fields=["organization", "imei"],
                name="inv_serial_imei_unique",
                condition=models.Q(imei__isnull=False),
            ),
            models.CheckConstraint(
                condition=~models.Q(serial_number="")
                & models.Q(serial_number=Trim("serial_number")),
                name="inv_serial_number_nonempty",
            ),
            models.CheckConstraint(
                condition=models.Q(imei__isnull=True)
                | models.Q(imei__regex=r"^[0-9]{15}$"),
                name="inv_serial_imei_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=SerialStatus.values),
                name="inv_serial_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(acquisition_cost__gte=0),
                name="inv_serial_cost_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    measured_weight__isnull=True, weight_unit__isnull=True
                )
                | models.Q(
                    measured_weight__isnull=False,
                    measured_weight__gt=0,
                    weight_unit__isnull=False,
                ),
                name="inv_serial_weight_pair",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status__in=["available", "quarantined", "damaged", "in_transit"]
                    )
                    & models.Q(current_location__isnull=False)
                )
                | (
                    models.Q(status__in=["sold", "disposed", "returned_to_supplier"])
                    & models.Q(current_location__isnull=True)
                ),
                name="inv_serial_location_state",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id and self.variant.tracking_mode != TrackingMode.SERIAL:
            raise ValidationError({"variant": "Serial tracking is required."})
        unit = self.weight_unit
        if unit is not None and unit.dimension != UnitDimension.MASS:
            raise ValidationError({"weight_unit": "Weight requires a mass unit."})
        location = self.current_location
        if location is not None:
            if (self.status == SerialStatus.IN_TRANSIT) != (
                location.location_type == LocationType.TRANSIT
            ):
                raise ValidationError(
                    {"current_location": "Transit status must match location."}
                )

    def __str__(self) -> str:
        return self.serial_number


class InventoryBalance(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="inventory_balances",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="inventory_balances",
    )
    location = models.ForeignKey(
        "StockLocation", on_delete=models.PROTECT, related_name="inventory_balances"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="inventory_balances",
    )
    lot = models.ForeignKey(
        "StockLot",
        on_delete=models.PROTECT,
        related_name="inventory_balances",
        null=True,
        blank=True,
    )
    on_hand = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    reserved = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    average_unit_cost = models.DecimalField(max_digits=20, decimal_places=6, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["location", "variant", "lot"],
                name="inv_balance_bucket_unique",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=models.Q(on_hand__gte=0), name="inv_balance_on_hand_gte_zero"
            ),
            models.CheckConstraint(
                condition=models.Q(reserved__gte=0),
                name="inv_balance_reserved_gte_zero",
            ),
            models.CheckConstraint(
                condition=models.Q(reserved__lte=models.F("on_hand")),
                name="inv_balance_reserved_lte_stock",
            ),
            models.CheckConstraint(
                condition=models.Q(average_unit_cost__gte=0),
                name="inv_balance_cost_gte_zero",
            ),
        ]
        indexes = [
            models.Index(
                fields=["organization", "store", "variant"],
                name="inv_inventorybalance_1_idx",
            ),
        ]

    @property
    def available_quantity(self) -> Decimal:
        """Unreserved physical quantity, not necessarily eligible for sale."""
        return self.on_hand - self.reserved

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, None, aggregate=True)
            validate_quantity(self.variant, self.on_hand, self.reserved)

    def __str__(self) -> str:
        return str(self.uuid)


class StockMovement(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="stock_movements"
    )
    location = models.ForeignKey(
        "StockLocation", on_delete=models.PROTECT, related_name="stock_movements"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    lot = models.ForeignKey(
        "StockLot",
        on_delete=models.PROTECT,
        related_name="stock_movements",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "SerialItem",
        on_delete=models.PROTECT,
        related_name="stock_movements",
        null=True,
        blank=True,
    )
    movement_type = models.CharField(max_length=24, choices=MovementType.choices)
    quantity_delta = models.DecimalField(max_digits=20, decimal_places=6)
    unit_cost = models.DecimalField(max_digits=20, decimal_places=6)
    currency_code = models.CharField(
        max_length=3, validators=[RegexValidator(r"^[A-Z]{3}$")]
    )
    base_unit = models.ForeignKey(
        "catalog.UnitOfMeasure",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    operation_id = models.UUIDField()
    line_number = models.PositiveIntegerField()
    source_type = models.CharField(max_length=64)
    source_uuid = models.UUIDField(null=True, blank=True)
    source_line_uuid = models.UUIDField(null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    reason = models.TextField(blank=True, default="")
    occurred_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "operation_id", "line_number"],
                name="inv_movement_operation_line",
            ),
            models.CheckConstraint(
                condition=models.Q(line_number__gt=0), name="inv_movement_line_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(movement_type__in=MovementType.values),
                name="inv_movement_type_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        movement_type__in=[
                            "opening",
                            "receipt",
                            "sale_return",
                            "adjustment_in",
                            "transfer_in",
                        ]
                    )
                    & models.Q(quantity_delta__gt=0)
                )
                | (
                    models.Q(
                        movement_type__in=[
                            "sale",
                            "purchase_return",
                            "adjustment_out",
                            "transfer_out",
                            "disposal",
                        ]
                    )
                    & models.Q(quantity_delta__lt=0)
                ),
                name="inv_movement_direction",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost__gte=0), name="inv_movement_cost_gte_zero"
            ),
            models.CheckConstraint(
                condition=models.Q(currency_code__regex=r"^[A-Z]{3}$"),
                name="inv_movement_currency_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(source_type=""), name="inv_movement_source_nonempty"
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="inv_movement_lot_or_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True)
                | models.Q(quantity_delta__in=[-1, 1]),
                name="inv_movement_serial_one",
            ),
        ]
        indexes = [
            models.Index(
                fields=["organization", "store", "variant", "occurred_at"],
                name="inv_stockmovement_1_idx",
            ),
            models.Index(
                fields=["organization", "source_type", "source_uuid"],
                name="inv_stockmovement_2_idx",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(self.variant, self.quantity_delta)
            if self.base_unit_id != self.variant.base_unit_id:
                raise ValidationError(
                    {"base_unit": "Movement must use the SKU base unit."}
                )
        if (
            self.organization_id
            and self.currency_code != self.organization.currency_code
        ):
            raise ValidationError({"currency_code": "Use the organization currency."})

    def __str__(self) -> str:
        return str(self.uuid)


class StockAdjustment(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_adjustments",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="stock_adjustments",
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    reason_type = models.CharField(max_length=24, choices=AdjustmentReason.choices)
    status = models.CharField(
        max_length=24, choices=AdjustmentStatus.choices, default=AdjustmentStatus.DRAFT
    )
    notes = models.TextField(blank=True, default="")
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_stock_adjustments",
        null=True,
        blank=True,
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "store", "organization"], name="inv_adj_id_store_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="inv_adj_reference_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="inv_adj_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(reason_type__in=AdjustmentReason.values),
                name="inv_adj_reason_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=AdjustmentStatus.values),
                name="inv_adj_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status="posted", posted_at__isnull=False, approved_by__isnull=False
                )
                | (
                    ~models.Q(status="posted")
                    & models.Q(posted_at__isnull=True, approved_by__isnull=True)
                ),
                name="inv_adj_posted_state",
            ),
        ]

    def __str__(self) -> str:
        return self.reference_number


class StockAdjustmentLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_adjustment_lines",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="stock_adjustment_lines",
    )
    adjustment = models.ForeignKey(
        "StockAdjustment", on_delete=models.PROTECT, related_name="lines"
    )
    location = models.ForeignKey(
        "StockLocation", on_delete=models.PROTECT, related_name="stock_adjustment_lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_adjustment_lines",
    )
    lot = models.ForeignKey(
        "StockLot",
        on_delete=models.PROTECT,
        related_name="stock_adjustment_lines",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "SerialItem",
        on_delete=models.PROTECT,
        related_name="stock_adjustment_lines",
        null=True,
        blank=True,
    )
    quantity_delta = models.DecimalField(max_digits=20, decimal_places=6)
    unit_cost = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    reason = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(quantity_delta=0), name="inv_adj_line_nonzero"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost__isnull=True) | models.Q(unit_cost__gte=0),
                name="inv_adj_line_cost_gte_zero",
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="inv_adj_line_lot_or_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True)
                | models.Q(quantity_delta__in=[-1, 1]),
                name="inv_adj_line_serial_one",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(self.variant, self.quantity_delta)

    def __str__(self) -> str:
        return str(self.uuid)


class StockTransfer(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_transfers",
    )
    source_location = models.ForeignKey(
        "StockLocation", on_delete=models.PROTECT, related_name="outgoing_transfers"
    )
    destination_location = models.ForeignKey(
        "StockLocation", on_delete=models.PROTECT, related_name="incoming_transfers"
    )
    transit_location = models.ForeignKey(
        "StockLocation",
        on_delete=models.PROTECT,
        related_name="transit_transfers",
        null=True,
        blank=True,
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    status = models.CharField(
        max_length=24, choices=TransferStatus.choices, default=TransferStatus.DRAFT
    )
    dispatched_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)
    dispatched_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="dispatched_stock_transfers",
        null=True,
        blank=True,
    )
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="received_stock_transfers",
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "organization"], name="inv_transfer_id_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"],
                name="inv_transfer_ref_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="inv_transfer_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=TransferStatus.values),
                name="inv_transfer_status_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(source_location=models.F("destination_location")),
                name="inv_transfer_distinct_ends",
            ),
            models.CheckConstraint(
                condition=models.Q(transit_location__isnull=True)
                | (
                    ~models.Q(transit_location=models.F("source_location"))
                    & ~models.Q(transit_location=models.F("destination_location"))
                ),
                name="inv_transfer_distinct_transit",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status__in=["dispatched", "received"])
                    & models.Q(
                        dispatched_at__isnull=False,
                        dispatched_by__isnull=False,
                        transit_location__isnull=False,
                    )
                )
                | (
                    models.Q(status__in=["draft", "cancelled"])
                    & models.Q(dispatched_at__isnull=True, dispatched_by__isnull=True)
                ),
                name="inv_transfer_dispatch_state",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status="received",
                    received_at__isnull=False,
                    received_by__isnull=False,
                )
                | (
                    ~models.Q(status="received")
                    & models.Q(received_at__isnull=True, received_by__isnull=True)
                ),
                name="inv_transfer_receive_state",
            ),
            models.CheckConstraint(
                condition=models.Q(received_at__isnull=True)
                | models.Q(received_at__gte=models.F("dispatched_at")),
                name="inv_transfer_date_order",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.source_location_id and self.destination_location_id:
            if LocationType.TRANSIT in {
                self.source_location.location_type,
                self.destination_location.location_type,
            }:
                raise ValidationError("Transfer endpoints cannot be transit locations.")
        transit = self.transit_location
        if transit is not None and self.source_location_id:
            if transit.location_type != LocationType.TRANSIT:
                raise ValidationError({"transit_location": "Use a transit location."})
            if transit.store_id != self.source_location.store_id:
                raise ValidationError(
                    {"transit_location": "Transit must belong to source store."}
                )

    def __str__(self) -> str:
        return self.reference_number


class StockTransferLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_transfer_lines",
    )
    transfer = models.ForeignKey(
        "StockTransfer", on_delete=models.PROTECT, related_name="lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_transfer_lines",
    )
    lot = models.ForeignKey(
        "StockLot",
        on_delete=models.PROTECT,
        related_name="stock_transfer_lines",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "SerialItem",
        on_delete=models.PROTECT,
        related_name="stock_transfer_lines",
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    dispatched_unit_cost = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="inv_transfer_line_qty_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(dispatched_unit_cost__isnull=True)
                | models.Q(dispatched_unit_cost__gte=0),
                name="inv_transfer_line_cost_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="inv_transfer_line_lot_serial",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True)
                | models.Q(quantity__in=[1]),
                name="inv_transfer_line_serial_one",
            ),
            models.UniqueConstraint(
                fields=["transfer", "serial_item"],
                name="inv_transfer_serial_once",
                condition=models.Q(serial_item__isnull=False),
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(self.variant, self.quantity)
        if (
            self.transfer_id
            and self.transfer.status
            in {TransferStatus.DISPATCHED, TransferStatus.RECEIVED}
            and self.dispatched_unit_cost is None
        ):
            raise ValidationError(
                {"dispatched_unit_cost": "Dispatch cost is required."}
            )

    def __str__(self) -> str:
        return str(self.uuid)


class StockCount(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_counts",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="stock_counts"
    )
    reference_number = models.CharField(
        max_length=100, validators=[RegexValidator(r"^[A-Z0-9][A-Z0-9_.-]*$")]
    )
    status = models.CharField(
        max_length=24, choices=CountStatus.choices, default=CountStatus.DRAFT
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_stock_counts",
        null=True,
        blank=True,
    )
    adjustment = models.ForeignKey(
        "StockAdjustment",
        on_delete=models.PROTECT,
        related_name="stock_counts",
        null=True,
        blank=True,
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "store", "organization"], name="inv_count_id_store_org"
            ),
            models.UniqueConstraint(
                fields=["organization", "reference_number"], name="inv_count_ref_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(reference_number__regex=r"^[A-Z0-9][A-Z0-9_.-]*$"),
                name="inv_count_ref_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=CountStatus.values),
                name="inv_count_status_valid",
            ),
            models.UniqueConstraint(
                fields=["adjustment"],
                name="inv_count_adjustment_once",
                condition=models.Q(adjustment__isnull=False),
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["draft", "cancelled"])
                | models.Q(started_at__isnull=False),
                name="inv_count_start_state",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status__in=["completed", "reconciled"])
                    & models.Q(completed_at__isnull=False)
                )
                | (
                    ~models.Q(status__in=["completed", "reconciled"])
                    & models.Q(completed_at__isnull=True)
                ),
                name="inv_count_complete_state",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status="reconciled",
                    reconciled_at__isnull=False,
                    approved_by__isnull=False,
                )
                | (
                    ~models.Q(status="reconciled")
                    & models.Q(
                        reconciled_at__isnull=True,
                        approved_by__isnull=True,
                        adjustment__isnull=True,
                    )
                ),
                name="inv_count_reconcile_state",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(completed_at__isnull=True)
                    | models.Q(completed_at__gte=models.F("started_at"))
                )
                & (
                    models.Q(reconciled_at__isnull=True)
                    | models.Q(reconciled_at__gte=models.F("completed_at"))
                ),
                name="inv_count_date_order",
            ),
        ]

    def __str__(self) -> str:
        return self.reference_number


class StockCountLine(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="stock_count_lines",
    )
    store = models.ForeignKey(
        "organizations.Store",
        on_delete=models.PROTECT,
        related_name="stock_count_lines",
    )
    count = models.ForeignKey(
        "StockCount", on_delete=models.PROTECT, related_name="lines"
    )
    location = models.ForeignKey(
        "StockLocation", on_delete=models.PROTECT, related_name="stock_count_lines"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_count_lines",
    )
    lot = models.ForeignKey(
        "StockLot",
        on_delete=models.PROTECT,
        related_name="stock_count_lines",
        null=True,
        blank=True,
    )
    serial_item = models.ForeignKey(
        "SerialItem",
        on_delete=models.PROTECT,
        related_name="stock_count_lines",
        null=True,
        blank=True,
    )
    expected_quantity = models.DecimalField(max_digits=20, decimal_places=6)
    counted_quantity = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    snapshot_at = models.DateTimeField(default=timezone.now)
    counted_at = models.DateTimeField(null=True, blank=True)
    snapshot_movement_id = models.PositiveBigIntegerField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expected_quantity__gte=0),
                name="inv_count_line_expected_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(counted_quantity__isnull=True)
                | models.Q(counted_quantity__gte=0),
                name="inv_count_line_counted_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(lot__isnull=True)
                | models.Q(serial_item__isnull=True),
                name="inv_count_line_lot_serial",
            ),
            models.UniqueConstraint(
                fields=["count", "location", "variant", "lot", "serial_item"],
                name="inv_count_line_bucket_unique",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=models.Q(
                    counted_quantity__isnull=True, counted_at__isnull=True
                )
                | models.Q(counted_quantity__isnull=False, counted_at__isnull=False),
                name="inv_count_line_counted_pair",
            ),
            models.CheckConstraint(
                condition=models.Q(counted_at__isnull=True)
                | models.Q(counted_at__gte=models.F("snapshot_at")),
                name="inv_count_line_time_order",
            ),
            models.CheckConstraint(
                condition=models.Q(serial_item__isnull=True)
                | (
                    models.Q(expected_quantity__in=[0, 1])
                    & (
                        models.Q(counted_quantity__isnull=True)
                        | models.Q(counted_quantity__in=[0, 1])
                    )
                ),
                name="inv_count_line_serial_qty",
            ),
        ]

    @property
    def variance(self) -> Decimal | None:
        if self.counted_quantity is None:
            return None
        return self.counted_quantity - self.expected_quantity

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            validate_tracking(self.variant, self.lot_id, self.serial_item_id)
            validate_quantity(
                self.variant, self.expected_quantity, self.counted_quantity
            )

    def __str__(self) -> str:
        return str(self.uuid)


class ReorderPolicy(AuditedModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="reorder_policies",
    )
    store = models.ForeignKey(
        "organizations.Store", on_delete=models.PROTECT, related_name="reorder_policies"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="reorder_policies",
    )
    minimum_stock = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    maximum_stock = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    safety_stock = models.DecimalField(max_digits=20, decimal_places=6, default=0)
    reorder_point = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    lead_time_days = models.PositiveIntegerField(default=0)
    minimum_order_quantity = models.DecimalField(
        max_digits=20, decimal_places=6, default=0
    )
    order_multiple = models.DecimalField(
        max_digits=20, decimal_places=6, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["store", "variant"], name="inv_reorder_store_sku_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(minimum_stock__gte=0),
                name="inv_reorder_minimum_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(safety_stock__gte=0), name="inv_reorder_safety_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(minimum_order_quantity__gte=0),
                name="inv_reorder_min_order_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(reorder_point__isnull=True)
                | models.Q(reorder_point__gte=0),
                name="inv_reorder_point_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(maximum_stock__isnull=True)
                | models.Q(maximum_stock__gte=models.F("minimum_stock")),
                name="inv_reorder_max_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(order_multiple__isnull=True)
                | models.Q(order_multiple__gt=0),
                name="inv_reorder_multiple_valid",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.variant_id:
            if self.variant.tracking_mode == TrackingMode.NONE:
                raise ValidationError(
                    {"variant": "Non-stock SKU cannot be replenished."}
                )
            validate_quantity(
                self.variant,
                self.minimum_stock,
                self.maximum_stock,
                self.safety_stock,
                self.reorder_point,
                self.minimum_order_quantity,
                self.order_multiple,
            )

    def __str__(self) -> str:
        return str(self.uuid)
