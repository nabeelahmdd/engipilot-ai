"""Mobile identifier syntax and fail-closed runtime configuration."""

import pytest

from engipilot_ai.core.config import get_settings
from engipilot_ai.main import create_app
from engipilot_ai.modules.identity.account_policy import normalize_mobile


@pytest.mark.parametrize(
    "value", ["1234567890", "+01", "+１２３４５６７８９", "+1 2025550123"]
)
def test_mobile_requires_canonical_international_syntax(value: str) -> None:
    with pytest.raises(ValueError):
        normalize_mobile(value)


def test_mobile_normalization() -> None:
    assert normalize_mobile(" +12025550123 ") == "+12025550123"


def test_mobile_disabled_by_default() -> None:
    assert "/api/v1/auth/mobile-otp/request" not in create_app().openapi()["paths"]


def test_mobile_requires_independent_key(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__MOBILE_OTP", "true")
        env.setenv("MOBILE_OTP_HMAC_KEY", "bad")
        get_settings.cache_clear()
        try:
            with pytest.raises(ValueError, match="MOBILE_OTP_HMAC_KEY"):
                create_app()
        finally:
            get_settings.cache_clear()
