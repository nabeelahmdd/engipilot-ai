"""Mobile/password opt-in route and service enforcement."""

import asyncio
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.main import create_app
from engipilot_ai.modules.identity.features import AuthFeatureDisabled
from engipilot_ai.modules.identity.services.login import LoginService


def test_mobile_password_disabled_by_default() -> None:
    assert "/api/v1/auth/mobile-password/login" not in create_app().openapi()["paths"]


def test_disabled_service_has_no_database_side_effects() -> None:
    session = AsyncMock(spec=AsyncSession)
    with pytest.raises(AuthFeatureDisabled):
        asyncio.run(
            LoginService.login_mobile(
                session,
                mobile="+12025550130",
                password="unused",
                client_type="browser",
            )
        )
    session.begin.assert_not_called()
