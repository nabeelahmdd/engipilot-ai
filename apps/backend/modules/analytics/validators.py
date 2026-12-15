"""Analytics snapshot validation."""

from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError


def validate_evidence(value: Any) -> None:
    if not isinstance(value, dict):
        raise ValidationError("Evidence must be a JSON object.")


def validate_timezone_name(value: str) -> None:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValidationError("Invalid IANA timezone.") from exc
