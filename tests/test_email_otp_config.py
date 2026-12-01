"""OTP startup and route policy."""

import pytest

from engipilot_ai.core.config import get_settings
from engipilot_ai.main import create_app


def test_otp_requires_separate_key(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__EMAIL_OTP", "true")
        env.setenv("EMAIL_OTP_HMAC_KEY", "invalid")
        get_settings.cache_clear()
        try:
            with pytest.raises(ValueError, match="EMAIL_OTP_HMAC_KEY"):
                create_app()
        finally:
            get_settings.cache_clear()


def test_otp_disabled_by_default() -> None:
    assert "/api/v1/auth/email-otp/request" not in create_app().openapi()["paths"]
