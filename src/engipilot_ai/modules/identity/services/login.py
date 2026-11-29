"""Email/password proof and delegation to shared session issuance."""

from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.modules.identity.features import require_email_password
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
    SessionResult,
    SessionService,
)

# Preserve the existing Python service interface for callers.
LoginResult = SessionResult

__all__ = [
    "AccountDisabled",
    "EmailNotVerified",
    "InvalidCredentials",
    "LoginResult",
    "LoginService",
]


class InvalidCredentials(Exception):
    """Email/password authentication failed."""


class LoginService:
    @staticmethod
    async def login(
        session: AsyncSession,
        *,
        email: str,
        password: str,
        client_type: Literal["browser", "native"],
    ) -> LoginResult:
        """Authenticate and create a per-device login session."""
        require_email_password()

        if not password or len(password) > MAX_PASSWORD_LENGTH:
            raise InvalidCredentials()

        if client_type not in ("browser", "native"):
            raise ValueError("Unsupported client type")

        # Do not disclose email syntax or account existence
        # through this public authentication operation.
        try:
            normalized_email = normalize_email(email)
        except ValueError as exc:
            raise InvalidCredentials() from exc

        # First transaction: read password hash without
        # holding an exclusive row lock.
        async with session.begin():
            user = await IdentityRepository.get_user_by_email(
                session,
                normalized_email,
            )
            stored_hash = user.password_hash if user is not None else None

        if stored_hash is None:
            await verify_unknown_password_async(password)
            raise InvalidCredentials()

        valid = await verify_password_async(
            password,
            stored_hash,
        )

        if not valid:
            raise InvalidCredentials()

        # Second transaction: lock and reread current account
        # before issuing any credentials.
        async with session.begin():
            current_user = await IdentityRepository.get_user_by_email_for_update(
                session,
                normalized_email,
            )

            if current_user is None or current_user.password_hash != stored_hash:
                # Password or identity changed during verification.
                raise InvalidCredentials()

            result = await SessionService.issue_for_authenticated_user(
                session,
                user=current_user,
                client_type=client_type,
            )

        return result
