"""Database integrity tests for identity ownership and provider uniqueness."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.social import SocialIdentity
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationRejected,
    AuthenticationService,
)
from engipilot_ai.modules.identity.tokens import AccessClaims, utcnow


def test_identity_database_constraints() -> None:
    asyncio.run(scenario())


async def scenario() -> None:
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
                email = f"constraint-{uuid.uuid4().hex}@example.com"
                subject = uuid.uuid4().hex
                async with factory() as session, session.begin():
                    first = User(email=email, is_email_verified=True)
                    second = User(email=f"second-{email}", is_email_verified=True)
                    session.add_all([first, second])
                    await session.flush()
                    first_id, second_id = first.id, second.id
                    second_uuid = second.uuid
                    device = await IdentityRepository.create_auth_session(
                        session,
                        user_id=first_id,
                        client_type="browser",
                        expires_at=utcnow() + timedelta(hours=1),
                    )
                    device_uuid = device.uuid
                    session.add(
                        SocialIdentity(
                            user_id=first_id, provider="google", subject=subject
                        )
                    )
                for invalid in (
                    User(),
                    User(email=email.upper()),
                    SocialIdentity(
                        user_id=second_id, provider="google", subject=subject
                    ),
                    SocialIdentity(
                        user_id=first_id, provider="google", subject=uuid.uuid4().hex
                    ),
                ):
                    async with factory() as session:
                        with pytest.raises(IntegrityError):
                            async with session.begin():
                                session.add(invalid)
                                await session.flush()
                async with factory() as session:
                    links = (
                        await session.scalars(
                            select(SocialIdentity).where(
                                SocialIdentity.user_id.in_([first_id, second_id])
                            )
                        )
                    ).all()
                    assert len(links) == 1 and links[0].user_id == first_id
                    claims = AccessClaims(
                        user_uuid=second_uuid,
                        session_uuid=device_uuid,
                        token_uuid=uuid.uuid4(),
                        auth_version=1,
                    )
                    with pytest.raises(AuthenticationRejected):
                        await AuthenticationService.require_authenticated_user(
                            session, claims
                        )
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
