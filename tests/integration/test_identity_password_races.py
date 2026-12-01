"""Deterministic password and registration races on separate connections."""

import asyncio
import uuid
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.email_outbox import EmailOutbox
from engipilot_ai.modules.identity.models.one_time_token import OneTimeToken
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.passwords import (
    hash_password_async,
    verify_password_async,
)
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.login import (
    InvalidCredentials,
    LoginService,
)
from engipilot_ai.modules.identity.services.registration import (
    EmailAlreadyRegistered,
    RegistrationResult,
    RegistrationService,
)


def test_concurrent_normalized_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("EMAIL_OUTBOX_KEY", Fernet.generate_key().decode("ascii"))
        env.setenv("AUTH__EMAIL_PASSWORD", "true")
        env.setenv("AUTH__PUBLIC_REGISTRATION", "true")
        get_settings.cache_clear()
        try:
            asyncio.run(registration_race())
        finally:
            get_settings.cache_clear()


async def registration_race() -> None:
    settings = get_settings()
    assert settings.app_env == "test"
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    email = f"signup-race-{uuid.uuid4().hex}@example.com"
    real_lookup = IdentityRepository.get_user_by_email
    ready = asyncio.Event()
    lookups = 0

    async def synchronized_lookup(session: AsyncSession, email: str) -> User | None:
        nonlocal lookups
        found = await real_lookup(session, email)
        lookups += 1
        if lookups == 2:
            ready.set()
        await ready.wait()
        return found

    async def register(address: str) -> RegistrationResult | None:
        async with factory() as session:
            try:
                return await RegistrationService.register(
                    session, email=address, password="StrongRacePassword@2026"
                )
            except EmailAlreadyRegistered:
                return None

    try:
        with patch.object(
            IdentityRepository, "get_user_by_email", side_effect=synchronized_lookup
        ):
            outcomes = await asyncio.wait_for(
                asyncio.gather(register(email), register(email.upper())), timeout=20
            )
        assert sum(result is not None for result in outcomes) == 1
        async with factory() as session:
            users = (
                await session.scalars(select(User).where(User.email == email))
            ).all()
            assert len(users) == 1
            user = users[0]
            assert not user.is_email_verified
            assert user.password_hash and user.password_hash.startswith("$argon2id$")
            tokens = (
                await session.scalars(
                    select(OneTimeToken).where(OneTimeToken.user_id == user.id)
                )
            ).all()
            messages = (
                await session.scalars(
                    select(EmailOutbox).where(EmailOutbox.user_id == user.id)
                )
            ).all()
            assert len(tokens) == len(messages) == 1
            assert tokens[0].purpose == "verify_email"
            assert messages[0].template == "verify_email"
    finally:
        try:
            async with factory() as session, session.begin():
                await session.execute(delete(User).where(User.email == email))
        finally:
            await engine.dispose()


@pytest.mark.parametrize("change", ["hash", "version", "identifier"])
def test_login_rejects_stale_password_proof(change: str) -> None:
    asyncio.run(stale_login(change))


async def stale_login(change: str) -> None:
    settings = get_settings()
    assert settings.app_env == "test"
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    email = f"login-race-{uuid.uuid4().hex}@example.com"
    replacement_email = f"changed-{email}"
    password = "OriginalRacePassword@2026"
    verified = asyncio.Event()
    changed = asyncio.Event()

    async def paused_verify(candidate: str, stored: str) -> bool:
        result = await verify_password_async(candidate, stored)
        verified.set()
        await changed.wait()
        return result

    async def attempt() -> None:
        async with factory() as session:
            with pytest.raises(InvalidCredentials):
                await LoginService.login(
                    session,
                    email=email,
                    password=password,
                    client_type="browser",
                )

    async def mutate() -> None:
        await verified.wait()
        async with factory() as session, session.begin():
            user = await IdentityRepository.get_user_by_email_for_update(session, email)
            assert user is not None
            if change == "hash":
                user.password_hash = await hash_password_async("NewRacePassword@2026")
            elif change == "version":
                user.auth_version += 1
            else:
                user.email = replacement_email
        changed.set()

    try:
        async with factory() as session, session.begin():
            user = User(
                email=email,
                is_email_verified=True,
                password_hash=await hash_password_async(password),
            )
            session.add(user)
            await session.flush()
            user_id = user.id
        with patch(
            "engipilot_ai.modules.identity.services.login.verify_password_async",
            side_effect=paused_verify,
        ):
            await asyncio.wait_for(asyncio.gather(attempt(), mutate()), timeout=20)
        async with factory() as session:
            assert (
                await session.scalar(
                    select(AuthSession).where(AuthSession.user_id == user_id)
                )
                is None
            )
    finally:
        try:
            async with factory() as session, session.begin():
                await session.execute(
                    delete(User).where(User.email.in_((email, replacement_email)))
                )
        finally:
            await engine.dispose()
