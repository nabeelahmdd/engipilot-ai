"""Email outbox retries, recovery, and transaction rollback."""

import asyncio
import uuid
from datetime import timedelta
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.email_outbox import EmailOutbox
from engipilot_ai.modules.identity.models.one_time_token import OneTimeToken
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.email_dispatcher import dispatch_one
from engipilot_ai.modules.identity.services.registration import RegistrationService
from engipilot_ai.modules.identity.tokens import utcnow


class RecordingSender:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.messages: list[tuple[str, str, str]] = []

    async def send(
        self, *, recipient: str, subject: str, body: str
    ) -> None:
        if self.fail:
            raise ConnectionError("SMTP temporarily unavailable")
        self.messages.append((recipient, subject, body))


async def exercise_retry_and_lease_recovery() -> None:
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
                email = f"mail-retry-{uuid.uuid4().hex}@example.com"
                async with factory() as session:
                    result = await RegistrationService.register(
                        session,
                        email=email,
                        password="SecurePassword@2026",
                    )

                async with factory() as session:
                    user = await session.scalar(
                        select(User).where(User.uuid == result.user_uuid)
                    )
                    assert user is not None
                    record = await session.scalar(
                        select(EmailOutbox).where(EmailOutbox.user_id == user.id)
                    )
                    assert record is not None
                    job_id = record.id

                assert await dispatch_one(
                    sender=RecordingSender(fail=True),
                    session_factory=factory,
                )

                async with factory() as session:
                    failed = await session.get(EmailOutbox, job_id)
                    assert failed is not None
                    assert failed.status == "pending"
                    assert failed.attempt_count == 1
                    assert failed.available_at > utcnow()

                # Simulate a worker crash after claiming a retry.
                async with factory() as session:
                    async with session.begin():
                        pending = await session.get(EmailOutbox, job_id)
                        assert pending is not None
                        pending.status = "processing"
                        pending.locked_until = utcnow() - timedelta(seconds=5)

                sender = RecordingSender()
                assert await dispatch_one(sender=sender, session_factory=factory)
                assert len(sender.messages) == 1
                assert sender.messages[0][0] == email
                assert result.verification_secret in sender.messages[0][2]

                async with factory() as session:
                    sent = await session.get(EmailOutbox, job_id)
                    assert sent is not None
                    assert sent.status == "sent"
                    assert sent.attempt_count == 2
                    assert sent.locked_until is None
                    assert sent.sent_at is not None

                assert not await dispatch_one(sender=sender, session_factory=factory)
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()


def test_email_worker_retry_and_expired_lease() -> None:
    asyncio.run(exercise_retry_and_lease_recovery())


async def exercise_outbox_failure_rolls_back_registration() -> None:
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    email = f"mail-rollback-{uuid.uuid4().hex}@example.com"
    try:
        async with engine.connect() as connection:
            outer = await connection.begin()
            try:
                factory = async_sessionmaker(
                    bind=connection,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                )
                with patch(
                    "engipilot_ai.modules.identity.repository."
                    "IdentityRepository.create_email_outbox",
                    side_effect=RuntimeError("Simulated outbox failure"),
                ):
                    async with factory() as session:
                        with pytest.raises(RuntimeError, match="Simulated outbox"):
                            await RegistrationService.register(
                                session,
                                email=email,
                                password="SecurePassword@2026",
                            )

                async with factory() as session:
                    user = await session.scalar(
                        select(User).where(User.email == email)
                    )
                    assert user is None
                    # A rolled-back registration must not persist orphan tokens.
                    leaked = await session.scalar(
                        select(OneTimeToken.id).join(
                            User,
                            OneTimeToken.user_id == User.id,
                        ).where(User.email == email)
                    )
                    assert leaked is None
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()


def test_outbox_failure_rolls_back_user() -> None:
    asyncio.run(exercise_outbox_failure_rolls_back_registration())
