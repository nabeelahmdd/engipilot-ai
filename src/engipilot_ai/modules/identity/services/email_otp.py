"""Existing-account email OTP login; provider proof precedes session issuance."""

import hmac
import secrets
import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.email_payload import get_email_payload_cipher
from engipilot_ai.modules.identity.features import require_email_otp
from engipilot_ai.modules.identity.models.email_otp import EmailOTPChallenge
from engipilot_ai.modules.identity.otp_repository import EmailOTPRepository
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.registration import normalize_email
from engipilot_ai.modules.identity.services.sessions import (
    SessionResult,
    SessionService,
)
from engipilot_ai.modules.identity.tokens import utcnow

OTP_TTL = timedelta(minutes=5)
OTP_COOLDOWN = timedelta(seconds=60)
OTP_WINDOW = timedelta(hours=1)
OTP_MAX_SENDS = 3
OTP_MAX_ATTEMPTS = 5


class InvalidEmailOTP(Exception):
    """Invalid, expired, exhausted or superseded challenge."""


def code_mac(challenge_id: uuid.UUID, email: str, auth_version: int, code: str) -> str:
    key = get_settings().email_otp_hmac_key
    if key is None:
        raise RuntimeError("EMAIL_OTP_HMAC_KEY is not configured")
    message = f"email-login-v1:{challenge_id}:{auth_version}:{email}:{code}"
    return hmac.digest(
        bytes.fromhex(key.get_secret_value()), message.encode("utf-8"), "sha256"
    ).hex()


class EmailOTPService:
    @staticmethod
    async def request(session: AsyncSession, *, email: str) -> uuid.UUID:
        """Always return an opaque ID; queue mail only for eligible accounts."""
        require_email_otp()
        challenge_id = uuid.uuid4()
        try:
            normalized = normalize_email(email)
        except ValueError:
            return challenge_id

        async with session.begin():
            user = await IdentityRepository.get_user_by_email_for_update(
                session, normalized
            )
            if user is None or not user.is_active or not user.is_email_verified:
                return challenge_id
            now = utcnow()
            if await EmailOTPRepository.recent_count(
                session, user.id, now - OTP_COOLDOWN
            ):
                return challenge_id
            if (
                await EmailOTPRepository.recent_count(
                    session, user.id, now - OTP_WINDOW
                )
                >= OTP_MAX_SENDS
            ):
                return challenge_id

            code = f"{secrets.randbelow(1_000_000):06d}"
            expiry = now + OTP_TTL
            await EmailOTPRepository.supersede(session, user.id, now)
            session.add(
                EmailOTPChallenge(
                    uuid=challenge_id,
                    user_id=user.id,
                    auth_version=user.auth_version,
                    code_mac=code_mac(
                        challenge_id, normalized, user.auth_version, code
                    ),
                    attempts=0,
                    expires_at=expiry,
                    created_at=now,
                )
            )
            payload = get_email_payload_cipher().encrypt_token(
                f"{code}:{int(expiry.timestamp())}"
            )
            await IdentityRepository.create_email_outbox(
                session,
                user_id=user.id,
                recipient_email=normalized,
                template="login_email_otp",
                encrypted_payload=payload,
            )
        return challenge_id

    @staticmethod
    async def verify(
        session: AsyncSession, *, email: str, challenge_id: uuid.UUID, code: str
    ) -> SessionResult:
        require_email_otp()
        try:
            normalized = normalize_email(email)
        except ValueError as exc:
            raise InvalidEmailOTP() from exc

        result: SessionResult | None = None
        async with session.begin():
            user = await IdentityRepository.get_user_by_email_for_update(
                session, normalized
            )
            if user is not None and user.is_active and user.is_email_verified:
                challenge = await EmailOTPRepository.get_challenge(
                    session, user.id, challenge_id
                )
                now = utcnow()
                if (
                    challenge is not None
                    and challenge.consumed_at is None
                    and challenge.expires_at > now
                    and challenge.attempts < OTP_MAX_ATTEMPTS
                    and challenge.auth_version == user.auth_version
                ):
                    challenge.attempts += 1
                    if (
                        len(code) == 6
                        and code.isascii()
                        and code.isdecimal()
                        and hmac.compare_digest(
                            challenge.code_mac,
                            code_mac(challenge_id, normalized, user.auth_version, code),
                        )
                    ):
                        challenge.consumed_at = now
                        result = await SessionService.issue_for_authenticated_user(
                            session, user=user, client_type="browser"
                        )
        # A failed guess must commit its attempt count, not roll back.
        if result is None:
            raise InvalidEmailOTP()
        return result
