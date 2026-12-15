"""Small JSON request boundary for session endpoints."""

import json

from django.http import HttpRequest


def json_object(request: HttpRequest, allowed: frozenset[str]) -> dict[str, str]:
    if request.content_type != "application/json":
        raise ValueError("Expected application/json.")
    if len(request.body) > 8192:
        raise ValueError("Request is too large.")
    try:
        value = json.loads(request.body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid JSON.") from exc
    if not isinstance(value, dict) or set(value) != allowed:
        raise ValueError("Invalid request fields.")
    result: dict[str, str] = {}
    for key, item in value.items():
        if not isinstance(item, str):
            raise ValueError("Expected string fields.")
        result[key] = item
    return result
