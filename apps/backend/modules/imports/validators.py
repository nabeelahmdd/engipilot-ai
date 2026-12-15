"""Validate configuration and JSON shape, never execute uploaded rules."""

import re
from typing import Any

from django.core.exceptions import ValidationError


def validate_object(value: Any) -> None:
    if not isinstance(value, dict):
        raise ValidationError("Expected a JSON object.")


def validate_string_list(value: Any) -> None:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item for item in value
    ):
        raise ValidationError("Expected a list of nonempty strings.")
    if len(set(value)) != len(value):
        raise ValidationError("Duplicate list entries.")


def validate_rules(value: Any) -> None:
    validate_object(value)
    allowed = {"min", "max", "min_length", "max_length", "choices", "pattern"}
    if set(value) - allowed:
        raise ValidationError("Unsupported validation rule.")
    if "pattern" in value:
        pattern = value["pattern"]
        # Only literal allowlisted patterns; arbitrary regex can cause ReDoS.
        if pattern not in (r"^[A-Z0-9][A-Z0-9_.-]*$", r"^[a-z0-9][a-z0-9_-]*$"):
            raise ValidationError("Pattern is not registered.")


def validate_normalization(value: Any) -> None:
    validate_object(value)
    allowed = {"trim", "case", "decimal_separator", "date_format", "choice_map"}
    if set(value) - allowed:
        raise ValidationError("Unsupported normalization rule.")
    if value.get("case", "none") not in ("none", "upper", "lower"):
        raise ValidationError("Unsupported case normalization.")
    if "trim" in value and not isinstance(value["trim"], bool):
        raise ValidationError("Trim must be Boolean.")
    if "date_format" in value and value["date_format"] not in (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
    ):
        raise ValidationError("Unsupported date format.")
    if value.get("decimal_separator", ".") not in (".", ","):
        raise ValidationError("Unsupported decimal separator.")
    if "choice_map" in value:
        validate_object(value["choice_map"])


def validate_digest(value: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValidationError("Expected a lowercase SHA-256 digest.")
