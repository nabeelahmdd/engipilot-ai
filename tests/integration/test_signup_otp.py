"""Real PostgreSQL tests for proof-before-account OTP registration."""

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
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.signup_otp import SignupOTPChallenge
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.signup_otp import (
    Channel,
    signup_cipher,
)
from engipilot_ai.modules.identity.services.signup_otp_worker import dispatch_one


class CapturingSender:
    def __init__(self) -> None:
        self.code = ""
        self.recipient = ""

    async def send(self, *, recipient: str, code: str) -> None:
        self.recipient = recipient
        self.code = code


class CapturingEmail:
    def __init__(self) -> None:
        self.code = ""
        self.recipient = ""

    async def send(self, *, recipient: str, subject: str, body: str) -> None:
        self.recipient = recipient
        self.code = body.split("Your registration code is ")[1].split(".")[0]


@pytest.mark.parametrize("channel", ["email", "mobile"])
def test_signup_lifecycle(monkeypatch: pytest.MonkeyPatch, channel: Channel) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__EMAIL_PASSWORD", "false")
        env.setenv("AUTH__EMAIL_OTP", "true")
        env.setenv("AUTH__MOBILE_OTP", "true")
        env.setenv("AUTH__PUBLIC_REGISTRATION", "true")
        env.setenv("EMAIL_OTP_HMAC_KEY", "ab" * 32)
        env.setenv("MOBILE_OTP_HMAC_KEY", "cd" * 32)
        env.setenv("EMAIL_OUTBOX_KEY", Fernet.generate_key().decode("ascii"))
        env.setenv("SMS_OUTBOX_KEY", Fernet.generate_key().decode("ascii"))
        get_settings.cache_clear()
        try:
            asyncio.run(scenario(channel))
        finally:
            get_settings.cache_clear()


async def scenario(channel: Channel) -> None:
    app = create_app()
    prefix = f"/api/v1/auth/{channel}-otp/register"
    assert f"{prefix}/request" in app.openapi()["paths"]
    assert "/api/v1/auth/register" not in app.openapi()["paths"]
    random_id = uuid.uuid4()
    recipient = (
        f"signup-{random_id.hex}@example.com"
        if channel == "email"
        else f"+1{2000000000 + random_id.int % 8000000000}"
    )
    column = User.email if channel == "email" else User.mobile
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
                payload = {channel: recipient}
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    requested = await client.post(f"{prefix}/request", json=payload)
                    assert requested.status_code == 202, requested.text
                    challenge = uuid.UUID(requested.json()["challenge_id"])
                    async with factory() as session:
                        assert (
                            await session.scalar(
                                select(User).where(column == recipient)
                            )
                            is None
                        )
                        row = await session.scalar(
                            select(SignupOTPChallenge).where(
                                SignupOTPChallenge.uuid == challenge
                            )
                        )
                        assert row is not None and row.encrypted_payload is not None
                        code = signup_cipher(channel).decrypt_token(
                            row.encrypted_payload
                        )
                        assert len(code) == 6 and code.isdigit()
                        assert code not in row.code_mac
                    email = CapturingEmail()
                    sms = CapturingSender()
                    assert await dispatch_one(
                        email_sender=email, sms_sender=sms, session_factory=factory
                    )
                    sender = email if channel == "email" else sms
                    assert sender.code == code and sender.recipient == recipient
                    async with factory() as session:
                        row = await session.scalar(
                            select(SignupOTPChallenge).where(
                                SignupOTPChallenge.uuid == challenge
                            )
                        )
                        assert row is not None
                        assert row.delivery_status == "sent"
                        assert row.encrypted_payload is None

                    body = {**payload, "challenge_id": str(challenge), "code": code}
                    login = await client.post(
                        f"/api/v1/auth/{channel}-otp/verify", json=body
                    )
                    assert login.status_code == 401
                    wrong = "000000" if code != "000000" else "111111"
                    denied = await client.post(
                        f"{prefix}/verify", json={**body, "code": wrong}
                    )
                    assert denied.status_code == 401
                    async with factory() as session:
                        row = await session.scalar(
                            select(SignupOTPChallenge).where(
                                SignupOTPChallenge.uuid == challenge
                            )
                        )
                        assert row is not None and row.attempts == 1
                        assert (
                            await session.scalar(
                                select(User).where(column == recipient)
                            )
                            is None
                        )
                    with patch(
                        "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                        return_value="signup-jwt",
                    ):
                        verified = await client.post(f"{prefix}/verify", json=body)
                    assert verified.status_code == 201, verified.text
                    assert verified.cookies.get("cp_refresh")
                    assert "refresh_token" not in verified.json()
                    async with factory() as session:
                        user = await session.scalar(
                            select(User).where(column == recipient)
                        )
                        assert user is not None and user.is_active
                        assert not user.is_staff and user.password_hash is None
                        assert user.is_email_verified == (channel == "email")
                        assert user.is_mobile_verified == (channel == "mobile")
                        devices = (
                            await session.scalars(
                                select(AuthSession).where(
                                    AuthSession.user_id == user.id
                                )
                            )
                        ).all()
                        assert len(devices) == 1
                    replay = await client.post(f"{prefix}/verify", json=body)
                    assert replay.status_code == 401
                    duplicate = await client.post(f"{prefix}/request", json=payload)
                    assert duplicate.status_code == 202
                    async with factory() as session:
                        assert (
                            await session.scalar(
                                select(SignupOTPChallenge).where(
                                    SignupOTPChallenge.uuid
                                    == uuid.UUID(duplicate.json()["challenge_id"])
                                )
                            )
                            is None
                        )
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
