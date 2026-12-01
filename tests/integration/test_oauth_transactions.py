"""Database-backed OAuth state isolation, expiry and replay coverage."""

import asyncio
from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.social import OAuthTransaction
from engipilot_ai.modules.identity.social.proof import proof_digest
from engipilot_ai.modules.identity.social.transactions import (
    InvalidOAuthTransaction,
    consume_transaction,
    start_transaction,
)
from engipilot_ai.modules.identity.tokens import utcnow


def test_oauth_state_lifecycle() -> None:
    asyncio.run(scenario())


async def scenario() -> None:
    cipher = Fernet(Fernet.generate_key())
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
                async with factory() as session:
                    started = await start_transaction(
                        session, provider="google", cipher=cipher
                    )
                async with factory() as session:
                    with pytest.raises(InvalidOAuthTransaction):
                        await consume_transaction(
                            session,
                            provider="apple",
                            state=started.proof.state,
                            browser_secret=started.browser_secret,
                            cipher=cipher,
                        )
                async with factory() as session:
                    with pytest.raises(InvalidOAuthTransaction):
                        await consume_transaction(
                            session,
                            provider="google",
                            state=started.proof.state,
                            browser_secret="wrong-browser",
                            cipher=cipher,
                        )
                async with factory() as session:
                    row = await session.scalar(
                        select(OAuthTransaction).where(
                            OAuthTransaction.state_digest
                            == proof_digest(started.proof.state)
                        )
                    )
                    assert row is not None
                    assert row.consumed_at is None
                    assert row.encrypted_verifier is not None
                    assert row.encrypted_verifier != started.proof.verifier.encode()
                    assert row.browser_digest != started.browser_secret
                async with factory() as session:
                    consumed = await consume_transaction(
                        session,
                        provider="google",
                        state=started.proof.state,
                        browser_secret=started.browser_secret,
                        cipher=cipher,
                    )
                assert consumed.verifier == started.proof.verifier
                assert consumed.nonce_digest == proof_digest(started.proof.nonce)
                async with factory() as session:
                    with pytest.raises(InvalidOAuthTransaction):
                        await consume_transaction(
                            session,
                            provider="google",
                            state=started.proof.state,
                            browser_secret=started.browser_secret,
                            cipher=cipher,
                        )
                async with factory() as session:
                    row = await session.scalar(
                        select(OAuthTransaction).where(
                            OAuthTransaction.state_digest
                            == proof_digest(started.proof.state)
                        )
                    )
                    assert row is not None
                    assert row.consumed_at is not None
                    assert row.encrypted_verifier is None

                async with factory() as session:
                    expired = await start_transaction(
                        session, provider="google", cipher=cipher
                    )
                async with factory() as session, session.begin():
                    row = await session.scalar(
                        select(OAuthTransaction).where(
                            OAuthTransaction.state_digest
                            == proof_digest(expired.proof.state)
                        )
                    )
                    assert row is not None
                    row.expires_at = utcnow() - timedelta(seconds=1)
                async with factory() as session:
                    with pytest.raises(InvalidOAuthTransaction):
                        await consume_transaction(
                            session,
                            provider="google",
                            state=expired.proof.state,
                            browser_secret=expired.browser_secret,
                            cipher=cipher,
                        )
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
