"""Real PostgreSQL/HTTP coverage of email OTP and shared session issuance."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from unittest.mock import patch

import pytest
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
from engipilot_ai.modules.identity.email_payload import get_email_payload_cipher
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.email_otp import EmailOTPChallenge
from engipilot_ai.modules.identity.models.email_outbox import EmailOutbox
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.email_dispatcher import dispatch_one
from engipilot_ai.modules.identity.services.email_otp import (
    EmailOTPService,
    InvalidEmailOTP,
)
from engipilot_ai.modules.identity.tokens import utcnow


class CapturingSender:
    def __init__(self) -> None:
        self.messages: list[str] = []

    async def send(self, *, recipient: str, subject: str, body: str) -> None:
        self.messages.append(body)


def test_email_otp_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH__EMAIL_OTP", "true")
    monkeypatch.setenv("AUTH__EMAIL_PASSWORD", "false")
    monkeypatch.setenv("EMAIL_OTP_HMAC_KEY", "ab" * 32)
    get_settings.cache_clear()
    try:
        asyncio.run(verify_otp_lifecycle())
    finally:
        get_settings.cache_clear()


async def verify_otp_lifecycle() -> None:
    app = create_app()
    paths = app.openapi()["paths"]
    assert "/api/v1/auth/login" not in paths
    assert "/api/v1/auth/email-otp/verify" in paths
    assert "/api/v1/auth/refresh" in paths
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
                email = f"otp-{uuid.uuid4().hex}@example.com"
                async with factory() as session, session.begin():
                    user = User(email=email, is_active=True, is_email_verified=True)
                    session.add(user)
                    await session.flush()
                    user_id = user.id

                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    url = "/api/v1/auth/email-otp"
                    request = await client.post(f"{url}/request", json={"email": email})
                    assert request.status_code == 202, request.text
                    assert request.headers["cache-control"] == "no-store"
                    challenge_id = uuid.UUID(request.json()["challenge_id"])
                    unknown = await client.post(
                        f"{url}/request", json={"email": "unknown@example.com"}
                    )
                    assert unknown.status_code == 202
                    assert unknown.json()["message"] == request.json()["message"]
                    cooldown = await client.post(
                        f"{url}/request", json={"email": email}
                    )
                    assert cooldown.status_code == 202
                    async with factory() as session:
                        row = await session.scalar(
                            select(EmailOTPChallenge).where(
                                EmailOTPChallenge.uuid == challenge_id
                            )
                        )
                        outbox = await session.scalar(
                            select(EmailOutbox).where(EmailOutbox.user_id == user_id)
                        )
                        assert row is not None and outbox is not None
                        code = (
                            get_email_payload_cipher()
                            .decrypt_token(outbox.encrypted_payload)
                            .split(":")[0]
                        )
                        assert len(code) == 6
                        assert len(row.code_mac) == 64 and row.code_mac != code
                        assert code.encode() not in outbox.encrypted_payload
                        assert code not in request.text

                    sender = CapturingSender()
                    assert await dispatch_one(sender=sender, session_factory=factory)
                    assert len(sender.messages) == 1 and code in sender.messages[0]
                    wrong = "000000" if code != "000000" else "111111"
                    body = {
                        "email": email,
                        "challenge_id": str(challenge_id),
                        "code": wrong,
                    }
                    rejected = await client.post(f"{url}/verify", json=body)
                    assert rejected.status_code == 401
                    async with factory() as session:
                        row = await session.scalar(
                            select(EmailOTPChallenge).where(
                                EmailOTPChallenge.uuid == challenge_id
                            )
                        )
                        assert row is not None and row.attempts == 1

                    # JWT signing failure rolls back consumption and session writes.
                    with patch(
                        "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                        side_effect=RuntimeError("signing failed"),
                    ):
                        async with factory() as session:
                            with pytest.raises(RuntimeError, match="signing failed"):
                                await EmailOTPService.verify(
                                    session,
                                    email=email,
                                    challenge_id=challenge_id,
                                    code=code,
                                )

                    with patch(
                        "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                        return_value="test-otp-jwt",
                    ):
                        success = await client.post(
                            f"{url}/verify", json={**body, "code": code}
                        )
                    assert success.status_code == 200, success.text
                    assert success.json()["access_token"] == "test-otp-jwt"
                    assert success.json()["csrf_token"]
                    assert "refresh_token" not in success.json()
                    assert success.cookies.get("cp_refresh")
                    assert "httponly" in success.headers["set-cookie"].lower()
                    replay = await client.post(
                        f"{url}/verify", json={**body, "code": code}
                    )
                    assert replay.status_code == 401
                    async with factory() as session, session.begin():
                        row = await session.scalar(
                            select(EmailOTPChallenge).where(
                                EmailOTPChallenge.uuid == challenge_id
                            )
                        )
                        device = await session.scalar(
                            select(AuthSession).where(AuthSession.user_id == user_id)
                        )
                        assert row is not None and row.consumed_at is not None
                        assert row.attempts == 2
                        assert device is not None
                        row.created_at = utcnow() - timedelta(seconds=61)

                    # Resend budget and five committed guesses per challenge.
                    async with factory() as session:
                        second = await EmailOTPService.request(session, email=email)
                    async with factory() as session:
                        outbox = await session.scalar(
                            select(EmailOutbox).where(
                                EmailOutbox.user_id == user_id,
                                EmailOutbox.status == "pending",
                            )
                        )
                        assert outbox is not None
                        second_code = (
                            get_email_payload_cipher()
                            .decrypt_token(outbox.encrypted_payload)
                            .split(":")[0]
                        )
                    wrong = "000000" if second_code != "000000" else "111111"
                    for _ in range(5):
                        async with factory() as session:
                            with pytest.raises(InvalidEmailOTP):
                                await EmailOTPService.verify(
                                    session,
                                    email=email,
                                    challenge_id=second,
                                    code=wrong,
                                )
                    async with factory() as session:
                        with pytest.raises(InvalidEmailOTP):
                            await EmailOTPService.verify(
                                session,
                                email=email,
                                challenge_id=second,
                                code=second_code,
                            )
                    async with factory() as session, session.begin():
                        row = await session.scalar(
                            select(EmailOTPChallenge).where(
                                EmailOTPChallenge.uuid == second
                            )
                        )
                        assert row is not None and row.attempts == 5
                        row.created_at = utcnow() - timedelta(seconds=61)
                    async with factory() as session:
                        third = await EmailOTPService.request(session, email=email)
                    async with factory() as session, session.begin():
                        row = await session.scalar(
                            select(EmailOTPChallenge).where(
                                EmailOTPChallenge.uuid == third
                            )
                        )
                        assert row is not None
                        row.created_at = utcnow() - timedelta(seconds=61)
                        row.expires_at = utcnow() - timedelta(seconds=1)
                    async with factory() as session:
                        fourth = await EmailOTPService.request(session, email=email)
                    async with factory() as session:
                        assert (
                            await session.scalar(
                                select(EmailOTPChallenge).where(
                                    EmailOTPChallenge.uuid == fourth
                                )
                            )
                            is None
                        )
                        with pytest.raises(InvalidEmailOTP):
                            # Use a fresh session because the SELECT autobegins.
                            async with factory() as verification:
                                await EmailOTPService.verify(
                                    verification,
                                    email=email,
                                    challenge_id=third,
                                    code="123456",
                                )
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
