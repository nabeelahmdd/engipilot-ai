"""Pure catalog validators; no stock or pricing side effects."""

from django.core.exceptions import ValidationError


def validate_gtin(value: str) -> None:
    if len(value) not in {8, 12, 13, 14} or not value.isascii() or not value.isdigit():
        raise ValidationError("GTIN must contain 8, 12, 13 or 14 ASCII digits.")
    total = sum(
        int(digit) * (3 if index % 2 == 0 else 1)
        for index, digit in enumerate(reversed(value[:-1]))
    )
    if (10 - total % 10) % 10 != int(value[-1]):
        raise ValidationError("Invalid GTIN check digit.")
