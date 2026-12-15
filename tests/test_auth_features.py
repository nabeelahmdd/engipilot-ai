"""Regression tests for deployment-scoped authentication policy."""

import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import AuthFeatures, get_settings
from engipilot_ai.main import create_app
from engipilot_ai.modules.identity.api.v1.routes import build_identity_router
from engipilot_ai.modules.identity.features import AuthFeatureDisabled
from engipilot_ai.modules.identity.services.login import LoginService
from engipilot_ai.modules.identity.services.registration import RegistrationService


@pytest.mark.parametrize(
    "method",
    ["apple", "github"],
)
def test_startup_rejects_unimplemented_provider(
    monkeypatch: pytest.MonkeyPatch, method: str
) -> None:
    with monkeypatch.context() as env:
        env.setenv(f"AUTH__{method.upper()}", "true")
        get_settings.cache_clear()
        try:
            with pytest.raises(ValueError, match=method):
                create_app()
        finally:
            get_settings.cache_clear()


def test_default_router_preserves_all_endpoints() -> None:
    app = create_app()
    paths = app.openapi()["paths"]
    assert {
        f"/api/v1/auth/{name}"
        for name in (
            "register",
            "login",
            "verify-email",
            "resend-verification",
            "forgot-password",
            "reset-password",
            "change-password",
            "refresh",
            "logout",
            "me",
        )
    } <= paths.keys()
    assert {"get", "patch"} <= paths["/api/v1/auth/me"].keys()


def test_signup_disabled_only_removes_registration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__PUBLIC_REGISTRATION", "false")
        get_settings.cache_clear()
        try:
            app = create_app()
            paths = app.openapi()["paths"]
            assert "/api/v1/auth/register" not in paths
            assert "/api/v1/auth/login" in paths
            assert "/api/v1/auth/verify-email" in paths
            assert "/api/v1/auth/resend-verification" in paths
            assert "/api/v1/auth/forgot-password" in paths
            assert "/api/v1/auth/refresh" in paths

            async def request() -> None:
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    response = await client.post("/api/v1/auth/register", json={})
                    assert response.status_code == 404

            asyncio.run(request())
            session = AsyncMock(spec=AsyncSession)
            with pytest.raises(AuthFeatureDisabled):
                asyncio.run(
                    RegistrationService.register(
                        session, email="test@example.com", password="unused"
                    )
                )
            session.begin.assert_not_called()
        finally:
            get_settings.cache_clear()

    assert "/api/v1/auth/register" in create_app().openapi()["paths"]


def test_password_router_excluded_when_method_disabled() -> None:
    # OTP-only deployments retain common session endpoints.
    features = AuthFeatures(email_password=False, email_otp=True)
    router = build_identity_router(features)
    app = FastAPI()
    app.include_router(router)
    assert set(app.openapi()["paths"]) == {
        "/auth/refresh",
        "/auth/logout",
        "/auth/me",
        "/auth/capabilities",
        "/auth/email-otp/request",
        "/auth/email-otp/verify",
        "/auth/email-otp/register/request",
        "/auth/email-otp/register/verify",
    }


def test_direct_password_login_cannot_bypass_feature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__EMAIL_PASSWORD", "false")
        env.setenv("AUTH__EMAIL_OTP", "true")
        get_settings.cache_clear()
        try:
            session = AsyncMock(spec=AsyncSession)
            with pytest.raises(AuthFeatureDisabled):
                asyncio.run(
                    LoginService.login(
                        session,
                        email="test@example.com",
                        password="unused",
                        client_type="browser",
                    )
                )
            session.begin.assert_not_called()
        finally:
            get_settings.cache_clear()
