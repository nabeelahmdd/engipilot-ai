"""Live permission checks, default denial and immediate revocation."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.rbac import (
    Permission,
    Role,
    RolePermission,
    UserRole,
)
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationRejected,
)
from engipilot_ai.modules.identity.services.authorization import (
    PermissionDenied,
    require_permission,
    validate_permission_code,
)
from engipilot_ai.modules.identity.tokens import AccessClaims, utcnow


@pytest.mark.parametrize("code", ["", "*", "admin ALL", "A" * 151])
def test_reject_invalid_permission_code(code: str) -> None:
    with pytest.raises(ValueError):
        validate_permission_code(code)


def test_live_permissions() -> None:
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
                async with factory() as session, session.begin():
                    user = User(
                        email=f"rbac-{uuid.uuid4().hex}@example.com",
                        is_email_verified=True,
                        is_staff=True,
                    )
                    role = Role(code=f"reader-{uuid.uuid4().hex}")
                    permission = Permission(code=f"read:{uuid.uuid4().hex}")
                    session.add_all([user, role, permission])
                    await session.flush()
                    user_id, role_id = user.id, role.id
                    code = permission.code
                    session.add(
                        RolePermission(role_id=role.id, permission_id=permission.id)
                    )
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
                async with factory() as session:
                    with pytest.raises(PermissionDenied):
                        await require_permission(session, claims, code)
                async with factory() as session, session.begin():
                    session.add(UserRole(user_id=user_id, role_id=role_id))
                async with factory() as session:
                    current = await require_permission(session, claims, code)
                    assert current.id == user_id
                    with pytest.raises(PermissionDenied):
                        await require_permission(
                            session, claims, "ungranted:permission"
                        )
                async with factory() as session, session.begin():
                    await session.execute(
                        delete(UserRole).where(UserRole.user_id == user_id)
                    )
                async with factory() as session:
                    with pytest.raises(PermissionDenied):
                        await require_permission(session, claims, code)
                    bad = AccessClaims(
                        user_uuid=uuid.uuid4(),
                        session_uuid=claims.session_uuid,
                        token_uuid=uuid.uuid4(),
                        auth_version=claims.auth_version,
                    )
                    with pytest.raises(AuthenticationRejected):
                        await require_permission(session, bad, code)
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
