"""Shared initial session issuance after provider-specific proof succeeds."""

import uuid
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.account_policy import has_verified_mobile
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.tokens import (
    digest_secret,
    issue_access_token,
    random_secret,
    utcnow,
)


class AccountDisabled(Exception):
    """Authenticated account is disabled."""


class EmailNotVerified(Exception):
    """Authenticated account lacks a verified email under current policy."""


class MobileNotVerified(Exception):
    """Account lacks a verified canonical mobile identifier."""


@dataclass(frozen=True, slots=True)
class SessionResult:
    """Internal initial credentials; never serialize or log this object."""

    user_uuid: uuid.UUID
    session_uuid: uuid.UUID
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    csrf_token: str | None = field(repr=False)
    expires_in: int


class SessionService:
    @staticmethod
    async def issue_for_authenticated_user(
        session: AsyncSession,
        *,
        user: User,
        client_type: Literal["browser", "native"],
        verified_channel: Literal["email", "mobile"] = "email",
    ) -> SessionResult:
        """Issue credentials within the provider's existing transaction.

        Internal trusted boundary, not an authentication entry point.
        Caller must verify provider-specific proof, lock and reread the
        current user row in this session, and consume any one-time proof
        within this same transaction. Caller owns commit/rollback.
        """
        if not session.in_transaction():
            raise RuntimeError("Session issuance requires an active transaction")

        if client_type not in ("browser", "native"):
            raise ValueError("Unsupported client type")

        if not user.is_active:
            raise AccountDisabled()

        if verified_channel == "email":
            if not user.is_email_verified:
                raise EmailNotVerified()
        elif verified_channel == "mobile":
            if not has_verified_mobile(user):
                raise MobileNotVerified()
        else:
            raise ValueError("Unsupported verified channel")

        settings = get_settings()
        session_expiry = utcnow() + timedelta(days=settings.refresh_session_days)
        refresh_secret = random_secret()
        csrf_secret = random_secret() if client_type == "browser" else None

        auth_session = await IdentityRepository.create_auth_session(
            session,
            user_id=user.id,
            client_type=client_type,
            expires_at=session_expiry,
            csrf_hash=(digest_secret(csrf_secret) if csrf_secret is not None else None),
        )

        await IdentityRepository.create_refresh_credential(
            session,
            session_id=auth_session.id,
            token_hash=digest_secret(refresh_secret),
            expires_at=session_expiry,
        )

        access_token = issue_access_token(
            user_uuid=user.uuid,
            session_uuid=auth_session.uuid,
            auth_version=user.auth_version,
        )

        return SessionResult(
            user_uuid=user.uuid,
            session_uuid=auth_session.uuid,
            access_token=access_token,
            refresh_token=refresh_secret,
            csrf_token=csrf_secret,
            expires_in=settings.jwt_access_minutes * 60,
        )
