"""Shared tracking mode and quantity precision validation."""

from decimal import Decimal

from django.core.exceptions import ValidationError

from modules.catalog.choices import TrackingMode
from modules.catalog.models import ProductVariant


def validate_quantity(variant: ProductVariant, *quantities: Decimal | None) -> None:
    quantum = Decimal(1).scaleb(-variant.quantity_precision)
    for quantity in quantities:
        if quantity is not None and quantity.is_finite() and quantity % quantum:
            raise ValidationError("Quantity exceeds SKU precision.")


def validate_tracking(
    variant: ProductVariant,
    lot_id: int | None,
    serial_id: int | None,
    *,
    aggregate: bool = False,
) -> None:
    mode = variant.tracking_mode
    if mode == TrackingMode.NONE:
        raise ValidationError({"variant": "Non-stock SKU cannot have inventory."})
    if (mode == TrackingMode.LOT) != (lot_id is not None):
        raise ValidationError({"lot": "Lot must match the SKU tracking mode."})
    if aggregate:
        return
    if (mode == TrackingMode.SERIAL) != (serial_id is not None):
        raise ValidationError(
            {"serial_item": "Serial must match the SKU tracking mode."}
        )
