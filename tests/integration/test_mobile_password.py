"""PostgreSQL-backed mobile password login and credential rotation."""

import asyncio
import uuid
from collections.abc import AsyncIterator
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
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.passwords import hash_password_async
from engipilot_ai.modules.identity.services.change_password import ChangePasswordService
from engipilot_ai.modules.identity.tokens import AccessClaims


def test_mobile_password_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as env:
        env.setenv("AUTH__MOBILE_PASSWORD", "true")
        env.setenv("AUTH__EMAIL_PASSWORD", "false")
        env.setenv("AUTH__EMAIL_OTP", "false")
        env.setenv("AUTH__MOBILE_OTP", "false")
        get_settings.cache_clear()
        try:
            asyncio.run(scenario())
        finally:
            get_settings.cache_clear()


async def scenario() -> None:
    app = create_app()
    paths = app.openapi()["paths"]
    assert "/api/v1/auth/mobile-password/login" in paths
    assert "/api/v1/auth/change-password" in paths
    assert "/api/v1/auth/login" not in paths
    assert "/api/v1/auth/forgot-password" not in paths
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
                password = "MobilePassword@2026"
                replacement = "Replacement@2026"
                hashed = await hash_password_async(password)
                mobile = "+12025550130"
                async with factory() as session, session.begin():
                    user = User(
                        mobile=mobile,
                        is_mobile_verified=True,
                        password_hash=hashed,
                    )
                    session.add_all(
                        [
                            user,
                            User(
                                mobile="+12025550131",
                                is_mobile_verified=False,
                                password_hash=hashed,
                            ),
                            User(
                                mobile="+12025550132",
                                is_mobile_verified=True,
                                is_active=False,
                                password_hash=hashed,
                            ),
                            User(
                                mobile="+12025550133",
                                is_mobile_verified=True,
                            ),
                        ]
                    )
                    await session.flush()
                    user_uuid = user.uuid
                    user_id = user.id

                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    url = "/api/v1/auth/mobile-password/login"
                    for number, supplied in [
                        (mobile, "wrong-password"),
                        ("+12025550131", password),
                        ("+12025550132", password),
                        ("+12025550133", password),
                        ("+12025550134", password),
                        ("2025550130", password),
                    ]:
                        rejected = await client.post(
                            url, json={"mobile": number, "password": supplied}
                        )
                        assert rejected.status_code == 401, rejected.text
                        assert rejected.json() == {
                            "detail": "Invalid mobile number or password"
                        }
                        assert "cp_refresh" not in rejected.cookies

                    async with factory() as session:
                        assert not (
                            await session.scalars(
                                select(AuthSession).where(
                                    AuthSession.user_id == user_id
                                )
                            )
                        ).all()

                    with patch(
                        "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                        return_value="mobile-password-jwt",
                    ):
                        logged_in = await client.post(
                            url, json={"mobile": mobile, "password": password}
                        )
                    assert logged_in.status_code == 200, logged_in.text
                    data = logged_in.json()
                    assert data["user_uuid"] == str(user_uuid)
                    assert data["csrf_token"]
                    assert "refresh_token" not in data
                    assert logged_in.cookies.get("cp_refresh")
                    assert "httponly" in logged_in.headers["set-cookie"].lower()
                    assert logged_in.headers["cache-control"] == "no-store"

                    claims = AccessClaims(
                        user_uuid=user_uuid,
                        session_uuid=uuid.UUID(data["session_uuid"]),
                        token_uuid=uuid.uuid4(),
                        auth_version=1,
                    )
                    async with factory() as session:
                        await ChangePasswordService.change_password(
                            session,
                            claims=claims,
                            current_password=password,
                            new_password=replacement,
                        )
                    async with factory() as session:
                        device = await session.scalar(
                            select(AuthSession).where(
                                AuthSession.uuid == claims.session_uuid
                            )
                        )
                        assert device is not None and device.revoked_at is not None
                        current = await session.get(User, user_id)
                        assert current is not None and current.auth_version == 2

                    stale = await client.post(
                        "/api/v1/auth/refresh",
                        headers={"X-CSRF-Token": data["csrf_token"]},
                    )
                    assert stale.status_code == 401
                    old = await client.post(
                        url, json={"mobile": mobile, "password": password}
                    )
                    assert old.status_code == 401
                    with patch(
                        "engipilot_ai.modules.identity.services.sessions.issue_access_token",
                        return_value="replacement-jwt",
                    ):
                        new = await client.post(
                            url, json={"mobile": mobile, "password": replacement}
                        )
                    assert new.status_code == 200, new.text
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
