"""Trusted provisioning only; never call directly from public request data."""

import re
import uuid
from typing import Literal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.modules.identity.models.rbac import (
    Permission,
    RBACAuditEvent,
    Role,
    RolePermission,
    UserRole,
)
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.authorization import (
    validate_permission_code,
)

Action = Literal[
    "create_role", "grant_permission", "revoke_permission", "grant_role", "revoke_role"
]


class ProvisioningRejected(ValueError):
    """Invalid or unavailable provisioning target."""


class TrustedRBAC:
    """Server-side operator API; caller must authenticate/authorize operator.

    All methods require an active caller-owned transaction. The caller is
    responsible for commit/rollback. Operator names are attribution, not proof.
    """

    def __init__(self, operator: str) -> None:
        if not re.fullmatch(r"[a-zA-Z0-9_.:@-]{1,100}", operator):
            raise ValueError("Invalid operator label")
        self.operator = operator

    @staticmethod
    async def _lock(session: AsyncSession) -> None:
        if not session.in_transaction():
            raise RuntimeError("Provisioning requires an active transaction")
        # One transaction-scoped lock for all package-managed RBAC writes.
        await session.execute(text("SELECT pg_advisory_xact_lock(719243, 18001)"))

    @staticmethod
    def _validate_role(code: str) -> None:
        if len(code) > 100:
            raise ValueError("Invalid role code")
        validate_permission_code(code)

    def _audit(
        self, session: AsyncSession, action: Action, role_code: str, subject: str
    ) -> None:
        session.add(
            RBACAuditEvent(
                operator=self.operator,
                action=action,
                role_code=role_code,
                subject=subject,
            )
        )

    @staticmethod
    async def _role(session: AsyncSession, code: str) -> Role:
        role = await session.scalar(select(Role).where(Role.code == code))
        if role is None:
            raise ProvisioningRejected("Unknown role")
        return role

    async def create_role(self, session: AsyncSession, code: str) -> bool:
        self._validate_role(code)
        await self._lock(session)
        existing = await session.scalar(select(Role).where(Role.code == code))
        if existing is not None:
            return False
        session.add(Role(code=code))
        self._audit(session, "create_role", code, code)
        await session.flush()
        return True

    async def set_permission(
        self,
        session: AsyncSession,
        *,
        role_code: str,
        permission_code: str,
        grant: bool,
    ) -> bool:
        self._validate_role(role_code)
        validate_permission_code(permission_code)
        await self._lock(session)
        role = await self._role(session, role_code)
        permission = await session.scalar(
            select(Permission).where(Permission.code == permission_code)
        )
        if permission is None:
            if not grant:
                return False
            permission = Permission(code=permission_code)
            session.add(permission)
            await session.flush()
        link = await session.scalar(
            select(RolePermission).where(
                RolePermission.role_id == role.id,
                RolePermission.permission_id == permission.id,
            )
        )
        if grant:
            if link is not None:
                return False
            session.add(RolePermission(role_id=role.id, permission_id=permission.id))
        else:
            if link is None:
                return False
            await session.delete(link)
        self._audit(
            session,
            "grant_permission" if grant else "revoke_permission",
            role_code,
            permission_code,
        )
        await session.flush()
        return True

    async def set_user_role(
        self,
        session: AsyncSession,
        *,
        user_uuid: uuid.UUID,
        role_code: str,
        grant: bool,
    ) -> bool:
        self._validate_role(role_code)
        await self._lock(session)
        role = await self._role(session, role_code)
        user = await session.scalar(
            select(User).where(User.uuid == user_uuid).with_for_update()
        )
        if user is None or (grant and not user.is_active):
            raise ProvisioningRejected("Unavailable account")
        link = await session.scalar(
            select(UserRole).where(
                UserRole.user_id == user.id, UserRole.role_id == role.id
            )
        )
        if grant:
            if link is not None:
                return False
            session.add(UserRole(user_id=user.id, role_id=role.id))
        else:
            if link is None:
                return False
            await session.delete(link)
        self._audit(
            session, "grant_role" if grant else "revoke_role", role_code, str(user_uuid)
        )
        await session.flush()
        return True
