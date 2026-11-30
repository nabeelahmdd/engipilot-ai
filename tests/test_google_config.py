"""Google route opt-in and fail-closed configuration."""

import pytest

from engipilot_ai.core.config import get_settings
from engipilot_ai.main import create_app


def test_google_disabled_by_default() -> None:
    assert "/api/v1/auth/google/start" not in create_app().openapi()["paths"]


def test_google_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__GOOGLE", "true")
        env.setenv("GOOGLE_CLIENT_ID", "")
        get_settings.cache_clear()
        try:
            with pytest.raises(ValueError, match="Google client credentials"):
                create_app()
        finally:
            get_settings.cache_clear()
