"""Password proof for verified email or mobile accounts."""

from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.modules.identity.account_policy import normalize_mobile
from engipilot_ai.modules.identity.features import (
    require_email_password,
    require_mobile_password,
)
from engipilot_ai.modules.identity.passwords import (
    MAX_PASSWORD_LENGTH,
    verify_password_async,
    verify_unknown_password_async,
)
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.registration import (
    normalize_email,
)
from engipilot_ai.modules.identity.services.sessions import (
    AccountDisabled,
    EmailNotVerified,
    MobileNotVerified,
    SessionResult,
    SessionService,
)

# Preserve the existing Python service interface for callers.
LoginResult = SessionResult

__all__ = [
    "AccountDisabled",
    "EmailNotVerified",
    "MobileNotVerified",
    "InvalidCredentials",
    "LoginResult",
    "LoginService",
]


class InvalidCredentials(Exception):
    """Password authentication failed."""


class LoginService:
    @staticmethod
    async def login(
        session: AsyncSession,
        *,
        email: str,
        password: str,
        client_type: Literal["browser", "native"],
    ) -> LoginResult:
        """Retain the existing email/password service contract."""
        require_email_password()
        return await LoginService._authenticate(
            session,
            identifier=email,
            password=password,
            client_type=client_type,
            channel="email",
        )

    @staticmethod
    async def login_mobile(
        session: AsyncSession,
        *,
        mobile: str,
        password: str,
        client_type: Literal["browser", "native"],
    ) -> LoginResult:
        """Authenticate an existing verified mobile account."""
        require_mobile_password()
        return await LoginService._authenticate(
            session,
            identifier=mobile,
            password=password,
            client_type=client_type,
            channel="mobile",
        )

    @staticmethod
    async def _authenticate(
        session: AsyncSession,
        *,
        identifier: str,
        password: str,
        client_type: Literal["browser", "native"],
        channel: Literal["email", "mobile"],
    ) -> LoginResult:
        if not password or len(password) > MAX_PASSWORD_LENGTH:
            raise InvalidCredentials()
        if client_type not in ("browser", "native"):
            raise ValueError("Unsupported client type")
        try:
            normalized = (
                normalize_email(identifier)
                if channel == "email"
                else normalize_mobile(identifier)
            )
        except ValueError as exc:
            raise InvalidCredentials() from exc

        lookup = (
            IdentityRepository.get_user_by_email
            if channel == "email"
            else IdentityRepository.get_user_by_mobile
        )
        lock = (
            IdentityRepository.get_user_by_email_for_update
            if channel == "email"
            else IdentityRepository.get_user_by_mobile_for_update
        )
        async with session.begin():
            user = await lookup(session, normalized)
            stored_hash = user.password_hash if user is not None else None
            user_id = user.id if user is not None else None
            version = user.auth_version if user is not None else None

        # Argon2id work stays outside the exclusive database lock.
        if stored_hash is None:
            await verify_unknown_password_async(password)
            raise InvalidCredentials()
        if not await verify_password_async(password, stored_hash):
            raise InvalidCredentials()

        async with session.begin():
            current_user = await lock(session, normalized)
            if (
                current_user is None
                or current_user.id != user_id
                or current_user.auth_version != version
                or current_user.password_hash != stored_hash
            ):
                raise InvalidCredentials()
            result = await SessionService.issue_for_authenticated_user(
                session,
                user=current_user,
                client_type=client_type,
                verified_channel=channel,
            )
        return result
