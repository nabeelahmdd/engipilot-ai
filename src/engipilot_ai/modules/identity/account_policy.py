"""Verified identity policy shared by session access, refresh and profile."""

import re

from engipilot_ai.modules.identity.models.user import User


def normalize_mobile(mobile: str) -> str:
    """Require canonical international E.164 syntax; no region guessing."""
    normalized = mobile.strip()
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", normalized):
        raise ValueError("Use an international E.164 mobile number")
    return normalized


def has_verified_mobile(user: User) -> bool:
    if not user.is_mobile_verified or user.mobile is None:
        return False
    try:
        return normalize_mobile(user.mobile) == user.mobile
    except ValueError:
        return False


def has_verified_identity(user: User) -> bool:
    return bool(user.is_email_verified or has_verified_mobile(user))
