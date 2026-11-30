"""Identity race tests using separate PostgreSQL connections, not savepoints."""

import asyncio
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.refresh_credential import RefreshCredential
from engipilot_ai.modules.identity.models.social import OAuthTransaction
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationRejected,
    AuthenticationService,
)
from engipilot_ai.modules.identity.services.logout import LogoutService
from engipilot_ai.modules.identity.services.refresh import (
    InvalidRefreshToken,
    RefreshResult,
    RefreshService,
)
from engipilot_ai.modules.identity.services.sessions import SessionService
from engipilot_ai.modules.identity.social.proof import proof_digest
from engipilot_ai.modules.identity.social.transactions import (
    ConsumedOAuth,
    InvalidOAuthTransaction,
    consume_transaction,
    start_transaction,
)
from engipilot_ai.modules.identity.tokens import (
    signing_key,
    validate_access_token,
    verification_key,
)


@pytest.fixture
def rsa_keys(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = tmp_path / "private.pem"
    public = tmp_path / "public.pem"
    private.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    public.write_bytes(
        key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    monkeypatch.setenv("JWT_PRIVATE_KEY_FILE", str(private))
    monkeypatch.setenv("JWT_PUBLIC_KEY_FILE", str(public))
    get_settings.cache_clear()
    signing_key.cache_clear()
    verification_key.cache_clear()
    yield
    get_settings.cache_clear()
    signing_key.cache_clear()
    verification_key.cache_clear()


@pytest.mark.parametrize("opponent", ["refresh", "logout"])
def test_refresh_race(opponent: str, rsa_keys: None) -> None:
    asyncio.run(refresh_race(opponent))


async def refresh_race(opponent: str) -> None:
    settings = get_settings()
    assert settings.app_env == "test", "Committed fixtures require APP_ENV=test"
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    email = f"race-{uuid.uuid4().hex}@example.com"
    try:
        async with factory() as session, session.begin():
            user = User(email=email, is_email_verified=True)
            session.add(user)
            await session.flush()
            issued = await SessionService.issue_for_authenticated_user(
                session, user=user, client_type="browser"
            )
            user_id = user.id
        claims = validate_access_token(issued.access_token)
        assert claims.user_uuid == issued.user_uuid
        assert issued.csrf_token is not None
        csrf = issued.csrf_token
        async with factory() as session:
            current = await AuthenticationService.require_authenticated_user(
                session, claims
            )
            assert current.id == user_id

        # Each worker has an independent connection and transaction.
        ready = asyncio.Event()

        async def rotate() -> RefreshResult | None:
            async with factory() as session:
                await ready.wait()
                try:
                    return await RefreshService.rotate(
                        session,
                        refresh_secret=issued.refresh_token,
                        csrf_secret=csrf,
                    )
                except InvalidRefreshToken:
                    return None

        async def logout() -> None:
            async with factory() as session:
                await ready.wait()
                await LogoutService.logout(
                    session,
                    refresh_secret=issued.refresh_token,
                    csrf_secret=csrf,
                )

        first = asyncio.create_task(rotate())
        second = asyncio.create_task(rotate() if opponent == "refresh" else logout())
        ready.set()
        outcomes = await asyncio.wait_for(asyncio.gather(first, second), timeout=15)
        successful = [x for x in outcomes if isinstance(x, RefreshResult)]
        if opponent == "refresh":
            # A replay invalidates the whole device, including the new credential.
            assert len(successful) == 1
        else:
            assert len(successful) <= 1

        async with factory() as session:
            device = await session.scalar(
                select(AuthSession).where(AuthSession.uuid == issued.session_uuid)
            )
            assert device is not None and device.revoked_at is not None
            credentials = (
                await session.scalars(
                    select(RefreshCredential).where(
                        RefreshCredential.session_id == device.id
                    )
                )
            ).all()
            assert len(credentials) == 1 + len(successful)
            with pytest.raises(AuthenticationRejected):
                await AuthenticationService.require_authenticated_user(session, claims)
        for result in successful:
            assert (
                validate_access_token(result.access_token).user_uuid == claims.user_uuid
            )
            async with factory() as session:
                with pytest.raises(InvalidRefreshToken):
                    await RefreshService.rotate(
                        session,
                        refresh_secret=result.refresh_token,
                        csrf_secret=csrf,
                    )
    finally:
        try:
            async with factory() as session, session.begin():
                await session.execute(delete(User).where(User.email == email))
        finally:
            await engine.dispose()


def test_oauth_state_race() -> None:
    asyncio.run(oauth_race())


async def oauth_race() -> None:
    settings = get_settings()
    assert settings.app_env == "test"
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    cipher = Fernet(Fernet.generate_key())
    state_digest: str | None = None
    try:
        async with factory() as session:
            started = await start_transaction(session, provider="google", cipher=cipher)
        state_digest = proof_digest(started.proof.state)
        ready = asyncio.Event()

        async def consume() -> ConsumedOAuth | None:
            async with factory() as session:
                await ready.wait()
                try:
                    return await consume_transaction(
                        session,
                        provider="google",
                        state=started.proof.state,
                        browser_secret=started.browser_secret,
                        cipher=cipher,
                    )
                except InvalidOAuthTransaction:
                    return None

        tasks = [asyncio.create_task(consume()) for _ in range(2)]
        ready.set()
        outcomes = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
        successful = [x for x in outcomes if x is not None]
        assert len(successful) == 1
        assert successful[0].verifier == started.proof.verifier
        async with factory() as session:
            row = await session.scalar(
                select(OAuthTransaction).where(
                    OAuthTransaction.state_digest == state_digest
                )
            )
            assert row is not None
            assert row.consumed_at is not None
            assert row.encrypted_verifier is None
    finally:
        try:
            if state_digest is not None:
                async with factory() as session, session.begin():
                    await session.execute(
                        delete(OAuthTransaction).where(
                            OAuthTransaction.state_digest == state_digest
                        )
                    )
        finally:
            await engine.dispose()
