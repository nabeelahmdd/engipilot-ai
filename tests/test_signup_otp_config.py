"""Signup is independently gated by the OTP provider and registration policy."""

import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import AuthFeatures, get_settings
from engipilot_ai.modules.identity.api.v1.routes import build_identity_router
from engipilot_ai.modules.identity.features import AuthFeatureDisabled
from engipilot_ai.modules.identity.services.signup_otp import SignupOTPService


@pytest.mark.parametrize("public_registration", [True, False])
def test_signup_route_policy(public_registration: bool) -> None:
    app = FastAPI()
    app.include_router(
        build_identity_router(
            AuthFeatures(
                email_password=False,
                email_otp=True,
                public_registration=public_registration,
            )
        )
    )
    paths = app.openapi()["paths"]
    assert ("/auth/email-otp/register/request" in paths) == public_registration
    assert "/auth/email-otp/verify" in paths
    assert "/auth/mobile-otp/register/request" not in paths


def test_signup_service_rejects_disabled_registration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__EMAIL_OTP", "true")
        env.setenv("AUTH__PUBLIC_REGISTRATION", "false")
        get_settings.cache_clear()
        try:
            session = AsyncMock(spec=AsyncSession)
            with pytest.raises(AuthFeatureDisabled):
                asyncio.run(
                    SignupOTPService.request(
                        session, channel="email", recipient="test@example.com"
                    )
                )
            session.begin.assert_not_called()
        finally:
            get_settings.cache_clear()
