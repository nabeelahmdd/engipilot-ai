"""Mobile OTP boundary conditions and independent-connection replay tests."""

import asyncio
import uuid
from datetime import timedelta
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.mobile_otp import MobileOTPChallenge
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.mobile_otp import (
    InvalidMobileOTP,
    MobileOTPService,
    sms_cipher,
)
from engipilot_ai.modules.identity.services.sessions import SessionResult
from engipilot_ai.modules.identity.tokens import utcnow


def configure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH__MOBILE_OTP", "true")
    monkeypatch.setenv("MOBILE_OTP_HMAC_KEY", "ab" * 32)
    monkeypatch.setenv("SMS_OUTBOX_KEY", Fernet.generate_key().decode("ascii"))
    get_settings.cache_clear()


async def read_code(
    factory: async_sessionmaker[AsyncSession], challenge_id: uuid.UUID
) -> str:
    async with factory() as session:
        record = await session.scalar(
            select(MobileOTPChallenge).where(MobileOTPChallenge.uuid == challenge_id)
        )
        assert record is not None and record.encrypted_payload is not None
        return sms_cipher().decrypt_token(record.encrypted_payload)


async def request_code(
    factory: async_sessionmaker[AsyncSession], mobile: str
) -> uuid.UUID:
    async with factory() as session:
        return await MobileOTPService.request(session, mobile=mobile)


async def reject(
    factory: async_sessionmaker[AsyncSession],
    mobile: str,
    challenge_id: uuid.UUID,
    code: str,
) -> None:
    async with factory() as session:
        with pytest.raises(InvalidMobileOTP):
            await MobileOTPService.verify(
                session, mobile=mobile, challenge_id=challenge_id, code=code
            )


@pytest.mark.parametrize(
    "case", ["exhausted", "expired", "version", "disabled", "superseded", "quota"]
)
def test_mobile_otp_boundaries(monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    with monkeypatch.context() as env:
        configure(env)
        try:
            asyncio.run(boundaries(case))
        finally:
            get_settings.cache_clear()


async def boundaries(case: str) -> None:
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            outer = await connection.begin()
            try:
                factory = async_sessionmaker(
                    connection,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                )
                mobile = "+12025550142"
                async with factory() as session, session.begin():
                    user = User(mobile=mobile, is_mobile_verified=True)
                    session.add(user)
                    await session.flush()
                    user_id = user.id
                challenge_id = await request_code(factory, mobile)
                code = await read_code(factory, challenge_id)
                if case == "exhausted":
                    wrong = "000000" if code != "000000" else "111111"
                    for _ in range(5):
                        await reject(factory, mobile, challenge_id, wrong)
                else:
                    async with factory() as session, session.begin():
                        row = await session.scalar(
                            select(MobileOTPChallenge).where(
                                MobileOTPChallenge.uuid == challenge_id
                            )
                        )
                        user = await session.get(User, user_id)
                        assert row is not None and user is not None
                        if case == "expired":
                            row.expires_at = utcnow() - timedelta(seconds=1)
                        elif case == "version":
                            user.auth_version += 1
                        elif case == "disabled":
                            user.is_active = False
                        elif case in ("superseded", "quota"):
                            row.created_at = utcnow() - timedelta(seconds=61)
                    if case in ("superseded", "quota"):
                        second = await request_code(factory, mobile)
                        await read_code(factory, second)
                        # Immediate retry returns a dummy ID, never queues again.
                        dummy = await request_code(factory, mobile)
                        async with factory() as session:
                            assert (
                                await session.scalar(
                                    select(MobileOTPChallenge).where(
                                        MobileOTPChallenge.uuid == dummy
                                    )
                                )
                                is None
                            )
                        if case == "quota":
                            async with factory() as session, session.begin():
                                row = await session.scalar(
                                    select(MobileOTPChallenge).where(
                                        MobileOTPChallenge.uuid == second
                                    )
                                )
                                assert row is not None
                                row.created_at = utcnow() - timedelta(seconds=61)
                            third = await request_code(factory, mobile)
                            await read_code(factory, third)
                            async with factory() as session, session.begin():
                                row = await session.scalar(
                                    select(MobileOTPChallenge).where(
                                        MobileOTPChallenge.uuid == third
                                    )
                                )
                                assert row is not None
                                row.created_at = utcnow() - timedelta(seconds=61)
                            fourth = await request_code(factory, mobile)
                            async with factory() as session:
                                assert (
                                    await session.scalar(
                                        select(MobileOTPChallenge).where(
                                            MobileOTPChallenge.uuid == fourth
                                        )
                                    )
                                    is None
                                )

                await reject(factory, mobile, challenge_id, code)
                async with factory() as session:
                    row = await session.scalar(
                        select(MobileOTPChallenge).where(
                            MobileOTPChallenge.uuid == challenge_id
                        )
                    )
                    assert row is not None
                    if case == "exhausted":
                        assert row.attempts == 5
                    if case in ("superseded", "quota"):
                        assert row.consumed_at is not None
                        assert row.encrypted_payload is None
                    assert not (
                        await session.scalars(
                            select(AuthSession).where(AuthSession.user_id == user_id)
                        )
                    ).all()
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()


def test_concurrent_mobile_otp(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        configure(env)
        try:
            asyncio.run(otp_race())
        finally:
            get_settings.cache_clear()


async def otp_race() -> None:
    settings = get_settings()
    assert settings.app_env == "test"
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    mobile = f"+1999{uuid.uuid4().int % 10**7:07d}"
    user_id: int | None = None
    try:
        async with factory() as session, session.begin():
            user = User(mobile=mobile, is_mobile_verified=True)
            session.add(user)
            await session.flush()
            user_id = user.id
        challenge_id = await request_code(factory, mobile)
        code = await read_code(factory, challenge_id)
        ready = asyncio.Event()

        async def verify() -> SessionResult | None:
            async with factory() as session:
                await ready.wait()
                try:
                    return await MobileOTPService.verify(
                        session, mobile=mobile, challenge_id=challenge_id, code=code
                    )
                except InvalidMobileOTP:
                    return None

        with patch(
            "engipilot_ai.modules.identity.services.sessions.issue_access_token",
            return_value="test-jwt",
        ):
            tasks = [asyncio.create_task(verify()) for _ in range(2)]
            ready.set()
            outcomes = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
        assert sum(result is not None for result in outcomes) == 1
        async with factory() as session:
            row = await session.scalar(
                select(MobileOTPChallenge).where(
                    MobileOTPChallenge.uuid == challenge_id
                )
            )
            assert row is not None and row.consumed_at is not None
            assert row.encrypted_payload is None
            assert row.attempts == 1
            devices = (
                await session.scalars(
                    select(AuthSession).where(AuthSession.user_id == user_id)
                )
            ).all()
            assert len(devices) == 1
    finally:
        try:
            if user_id is not None:
                async with factory() as session, session.begin():
                    await session.execute(delete(User).where(User.id == user_id))
        finally:
            await engine.dispose()
