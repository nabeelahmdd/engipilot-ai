"""Google browser login and explicit linking with mocked provider exchange."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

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
from engipilot_ai.modules.identity.api.v1.dependencies import require_access_claims
from engipilot_ai.modules.identity.models.social import SocialIdentity
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.passwords import hash_password_async
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.social.google import GoogleIdentity
from engipilot_ai.modules.identity.tokens import AccessClaims, utcnow


def test_google_auth_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__GOOGLE", "true")
        env.setenv("GOOGLE_CLIENT_ID", "test-client")
        env.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
        env.setenv("GOOGLE_REDIRECT_URI", "https://example.com/auth/google/callback")
        env.setenv("OAUTH_STATE_KEY", Fernet.generate_key().decode("ascii"))
        get_settings.cache_clear()
        try:
            asyncio.run(scenario())
        finally:
            get_settings.cache_clear()


async def scenario() -> None:
    app = create_app()
    assert "/api/v1/auth/google/callback" in app.openapi()["paths"]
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
                email = f"google-{uuid.uuid4().hex}@example.com"
                password = "GoogleLink@2026"
                hashed = await hash_password_async(password)
                async with factory() as session, session.begin():
                    user = User(
                        email=email,
                        is_email_verified=True,
                        password_hash=hashed,
                    )
                    session.add(user)
                    await session.flush()
                    user_id = user.id
                    device = await IdentityRepository.create_auth_session(
                        session,
                        user_id=user.id,
                        client_type="browser",
                        expires_at=utcnow() + timedelta(hours=1),
                    )
                    claims = AccessClaims(
                        user_uuid=user.uuid,
                        session_uuid=device.uuid,
                        token_uuid=uuid.uuid4(),
                        auth_version=user.auth_version,
                    )
                app.dependency_overrides[require_access_claims] = lambda: claims
                provider = GoogleIdentity(subject="stable-google-subject", email=email)

                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    url = "/api/v1/auth/google"
                    with patch(
                        "engipilot_ai.modules.identity.social.google_service.exchange_google_code",
                        return_value=provider,
                    ) as exchange:
                        start = await client.post(f"{url}/start")
                        assert start.status_code == 200, start.text
                        state = parse_qs(
                            urlsplit(start.json()["authorization_url"]).query
                        )["state"][0]
                        assert "httponly" in start.headers["set-cookie"].lower()
                        body = {"state": state, "code": "provider-code"}
                        # Matching verified email is not sufficient to sign in.
                        denied = await client.post(f"{url}/callback", json=body)
                        assert denied.status_code == 401
                        replay = await client.post(f"{url}/callback", json=body)
                        assert replay.status_code == 401
                        assert exchange.await_count == 1

                        wrong = await client.post(
                            f"{url}/link/start", json={"password": "wrong"}
                        )
                        assert wrong.status_code == 401
                        link = await client.post(
                            f"{url}/link/start", json={"password": password}
                        )
                        assert link.status_code == 200, link.text
                        state = parse_qs(
                            urlsplit(link.json()["authorization_url"]).query
                        )["state"][0]
                        body = {"state": state, "code": "provider-code"}
                        wrong_intent = await client.post(f"{url}/callback", json=body)
                        assert wrong_intent.status_code == 401
                        assert exchange.await_count == 1
                        linked = await client.post(f"{url}/link/callback", json=body)
                        assert linked.status_code == 204, linked.text
                        async with factory() as session:
                            record = await session.scalar(
                                select(SocialIdentity).where(
                                    SocialIdentity.user_id == user_id
                                )
                            )
                            assert record is not None
                            assert record.subject == provider.subject
                            assert record.provider == "google"

                        start = await client.post(f"{url}/start")
                        state = parse_qs(
                            urlsplit(start.json()["authorization_url"]).query
                        )["state"][0]
                        body = {"state": state, "code": "provider-code"}
                        with patch(
                            "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                            return_value="google-jwt",
                        ):
                            logged_in = await client.post(
                                f"{url}/callback", json=body
                            )
                        assert logged_in.status_code == 200, logged_in.text
                        assert logged_in.json()["user_uuid"] == str(claims.user_uuid)
                        assert logged_in.json()["access_token"] == "google-jwt"
                        assert logged_in.cookies.get("cp_refresh")
                        assert "refresh_token" not in logged_in.json()
                        assert logged_in.headers["cache-control"] == "no-store"
                        replay = await client.post(f"{url}/callback", json=body)
                        assert replay.status_code == 401
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
