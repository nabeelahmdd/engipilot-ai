"""Sales validation independent of checkout side effects."""

from decimal import Decimal

from django.core.exceptions import ValidationError

from modules.catalog.models import ProductVariant
from modules.inventory.validators import validate_quantity


def validate_sale_conversion(
    variant: ProductVariant, quantity: Decimal, factor: Decimal, base: Decimal
) -> None:
    if not all(value.is_finite() for value in (quantity, factor, base)):
        raise ValidationError("Quantities must be finite.")
    if quantity * factor != base:
        raise ValidationError("Base quantity must equal quantity times factor.")
    validate_quantity(variant, base)
