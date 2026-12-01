"""Trusted provisioning, transactional audit and live access revocation."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.models.rbac import RBACAuditEvent
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.authorization import (
    PermissionDenied,
    require_permission,
)
from engipilot_ai.modules.identity.services.rbac_admin import (
    ProvisioningRejected,
    TrustedRBAC,
)
from engipilot_ai.modules.identity.tokens import AccessClaims, utcnow


@pytest.mark.parametrize("operator", ["", "two words", "a" * 101])
def test_invalid_operator(operator: str) -> None:
    with pytest.raises(ValueError):
        TrustedRBAC(operator)


def test_trusted_provisioning() -> None:
    asyncio.run(provisioning_scenario())


async def provisioning_scenario() -> None:
    settings = get_settings()
    assert settings.app_env == "test"
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            outer = await connection.begin()
            try:
                factory = async_sessionmaker(
                    connection,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                )
                admin = TrustedRBAC("test-operator")
                role = f"editor-{uuid.uuid4().hex}"
                code = f"write:{uuid.uuid4().hex}"
                async with factory() as session:
                    with pytest.raises(RuntimeError, match="active transaction"):
                        await admin.create_role(session, role)
                async with factory() as session, session.begin():
                    user = User(
                        email=f"rbac-admin-{uuid.uuid4().hex}@example.com",
                        is_email_verified=True,
                    )
                    session.add(user)
                    await session.flush()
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
                    user_uuid = user.uuid
                    assert await admin.create_role(session, role)
                    assert not await admin.create_role(session, role)
                    assert await admin.set_permission(
                        session, role_code=role, permission_code=code, grant=True
                    )
                    assert not await admin.set_permission(
                        session, role_code=role, permission_code=code, grant=True
                    )
                    with pytest.raises(ProvisioningRejected):
                        await admin.set_user_role(
                            session,
                            user_uuid=uuid.uuid4(),
                            role_code=role,
                            grant=True,
                        )
                    assert await admin.set_user_role(
                        session, user_uuid=user_uuid, role_code=role, grant=True
                    )
                    assert not await admin.set_user_role(
                        session, user_uuid=user_uuid, role_code=role, grant=True
                    )
                async with factory() as session:
                    current = await require_permission(session, claims, code)
                    assert current.uuid == user_uuid
                async with factory() as session:
                    transaction = await session.begin()
                    assert await admin.set_permission(
                        session, role_code=role, permission_code=code, grant=False
                    )
                    await transaction.rollback()
                async with factory() as session:
                    current = await require_permission(session, claims, code)
                    assert current.uuid == user_uuid
                async with factory() as session, session.begin():
                    assert await admin.set_permission(
                        session, role_code=role, permission_code=code, grant=False
                    )
                    assert not await admin.set_permission(
                        session, role_code=role, permission_code=code, grant=False
                    )
                async with factory() as session:
                    with pytest.raises(PermissionDenied):
                        await require_permission(session, claims, code)
                async with factory() as session, session.begin():
                    assert await admin.set_permission(
                        session, role_code=role, permission_code=code, grant=True
                    )
                    assert await admin.set_user_role(
                        session, user_uuid=user_uuid, role_code=role, grant=False
                    )
                    assert not await admin.set_user_role(
                        session, user_uuid=user_uuid, role_code=role, grant=False
                    )
                async with factory() as session:
                    with pytest.raises(PermissionDenied):
                        await require_permission(session, claims, code)
                    events = (
                        await session.scalars(
                            select(RBACAuditEvent)
                            .where(RBACAuditEvent.role_code == role)
                            .order_by(RBACAuditEvent.id)
                        )
                    ).all()
                    assert [event.action for event in events] == [
                        "create_role",
                        "grant_permission",
                        "grant_role",
                        "revoke_permission",
                        "grant_permission",
                        "revoke_role",
                    ]
                    assert all(event.operator == "test-operator" for event in events)
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()
