"""PostgreSQL-backed phone-first login, SMS delivery and shared sessions."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_db_session
from engipilot_ai.main import create_app
from engipilot_ai.modules.identity.models.mobile_otp import MobileOTPChallenge
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.authentication import AuthenticationService
from engipilot_ai.modules.identity.services.mobile_otp import sms_cipher
from engipilot_ai.modules.identity.services.sms_worker import dispatch_one
from engipilot_ai.modules.identity.tokens import AccessClaims


class CapturingSender:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    async def send(self, *, recipient: str, code: str) -> None:
        self.messages.append((recipient, code))


def test_mobile_otp_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__MOBILE_OTP", "true")
        env.setenv("AUTH__EMAIL_PASSWORD", "false")
        env.setenv("MOBILE_OTP_HMAC_KEY", "ab" * 32)
        env.setenv("SMS_OUTBOX_KEY", Fernet.generate_key().decode("ascii"))
        get_settings.cache_clear()
        try:
            asyncio.run(scenario())
        finally:
            get_settings.cache_clear()


async def scenario() -> None:
    app = create_app()
    paths = app.openapi()["paths"]
    assert "/api/v1/auth/mobile-otp/request" in paths
    assert "/api/v1/auth/login" not in paths
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            outer = await connection.begin()
            try:
                factory = async_sessionmaker(
                    bind=connection,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                )

                async def override() -> AsyncIterator[AsyncSession]:
                    async with factory() as session:
                        yield session

                app.dependency_overrides[get_db_session] = override
                mobile = "+12025550123"
                async with factory() as session, session.begin():
                    user = User(
                        mobile=mobile,
                        is_active=True,
                        is_mobile_verified=True,
                    )
                    session.add(user)
                    await session.flush()
                    user_uuid = user.uuid

                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    url = "/api/v1/auth/mobile-otp"
                    requested = await client.post(
                        f"{url}/request", json={"mobile": mobile}
                    )
                    assert requested.status_code == 202, requested.text
                    challenge_id = uuid.UUID(requested.json()["challenge_id"])
                    unknown = await client.post(
                        f"{url}/request", json={"mobile": "+12025550124"}
                    )
                    assert unknown.status_code == 202
                    assert unknown.json()["message"] == requested.json()["message"]
                    async with factory() as session:
                        row = await session.scalar(
                            select(MobileOTPChallenge).where(
                                MobileOTPChallenge.uuid == challenge_id
                            )
                        )
                        assert row is not None
                        assert row.encrypted_payload is not None
                        code = sms_cipher().decrypt_token(row.encrypted_payload)
                        assert len(code) == 6
                        assert row.code_mac != code
                    sender = CapturingSender()
                    assert await dispatch_one(sender=sender, session_factory=factory)
                    assert sender.messages == [(mobile, code)]
                    async with factory() as session:
                        row = await session.scalar(
                            select(MobileOTPChallenge).where(
                                MobileOTPChallenge.uuid == challenge_id
                            )
                        )
                        assert row is not None
                        assert row.delivery_status == "sent"
                        assert row.encrypted_payload is None
                    body = {
                        "mobile": mobile,
                        "challenge_id": str(challenge_id),
                        "code": "000000" if code != "000000" else "111111",
                    }
                    rejected = await client.post(f"{url}/verify", json=body)
                    assert rejected.status_code == 401
                    async with factory() as session:
                        row = await session.scalar(
                            select(MobileOTPChallenge).where(
                                MobileOTPChallenge.uuid == challenge_id
                            )
                        )
                        assert row is not None and row.attempts == 1
                    with patch(
                        "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                        return_value="mobile-jwt",
                    ):
                        success = await client.post(
                            f"{url}/verify", json={**body, "code": code}
                        )
                    assert success.status_code == 200, success.text
                    data = success.json()
                    assert data["access_token"] == "mobile-jwt"
                    assert success.cookies.get("cp_refresh")
                    claims = AccessClaims(
                        user_uuid=user_uuid,
                        session_uuid=uuid.UUID(data["session_uuid"]),
                        token_uuid=uuid.uuid4(),
                        auth_version=1,
                    )
                    async with factory() as session:
                        current = (
                            await AuthenticationService.require_authenticated_user(
                                session, claims
                            )
                        )
                        assert current.email is None
                        assert current.is_mobile_verified
                    with patch(
                        "engipilot_ai.modules.identity.services.refresh.issue_access_token",
                        return_value="refreshed-jwt",
                    ):
                        refreshed = await client.post(
                            "/api/v1/auth/refresh",
                            headers={"X-CSRF-Token": data["csrf_token"]},
                        )
                    assert refreshed.status_code == 200, refreshed.text
                    replay = await client.post(
                        f"{url}/verify", json={**body, "code": code}
                    )
                    assert replay.status_code == 401
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
