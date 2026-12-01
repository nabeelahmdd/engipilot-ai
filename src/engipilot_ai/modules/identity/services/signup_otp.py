"""OTP registration with proof before account creation."""

import hashlib
import hmac
import uuid
from typing import Literal

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.account_policy import normalize_mobile
from engipilot_ai.modules.identity.email_payload import (
    EmailPayloadCipher,
    get_email_payload_cipher,
)
from engipilot_ai.modules.identity.features import (
    AuthFeatureDisabled,
    require_email_otp,
    require_mobile_otp,
)
from engipilot_ai.modules.identity.models.signup_otp import SignupOTPChallenge
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.otp_security import (
    OTP_COOLDOWN,
    OTP_MAX_ATTEMPTS,
    OTP_MAX_SENDS,
    OTP_TTL,
    OTP_WINDOW,
    generate_code,
    otp_mac,
)
from engipilot_ai.modules.identity.services.mobile_otp import sms_cipher
from engipilot_ai.modules.identity.services.registration import normalize_email
from engipilot_ai.modules.identity.services.sessions import (
    SessionResult,
    SessionService,
)
from engipilot_ai.modules.identity.tokens import utcnow

Channel = Literal["email", "mobile"]


class InvalidSignupOTP(Exception):
    """Signup proof invalid, expired, consumed, or identifier unavailable."""


def require_signup(channel: Channel) -> None:
    if not get_settings().auth.public_registration:
        raise AuthFeatureDisabled("Public registration is disabled")
    if channel == "email":
        require_email_otp()
    elif channel == "mobile":
        require_mobile_otp()
    else:
        raise ValueError("Unsupported signup channel")


def normalize(channel: Channel, recipient: str) -> str:
    if channel == "email":
        return normalize_email(recipient)
    return normalize_mobile(recipient)


def signup_cipher(channel: Channel) -> EmailPayloadCipher:
    return get_email_payload_cipher() if channel == "email" else sms_cipher()


def signup_mac(
    channel: Channel, challenge: uuid.UUID, recipient: str, code: str
) -> str:
    settings = get_settings()
    key = (
        settings.email_otp_hmac_key
        if channel == "email"
        else settings.mobile_otp_hmac_key
    )
    if key is None:
        raise RuntimeError("Signup OTP HMAC key is required")
    return otp_mac(
        key.get_secret_value(), f"signup-{channel}", challenge, recipient, 0, code
    )


async def lock_recipient(
    session: AsyncSession, channel: Channel, recipient: str
) -> None:
    # Serialize signup requests even when no account row exists.
    digest = hashlib.sha256(f"signup:{channel}:{recipient}".encode()).digest()
    key = int.from_bytes(digest[:8], "big", signed=True)
    await session.execute(select(func.pg_advisory_xact_lock(key)))


async def account_exists(
    session: AsyncSession, channel: Channel, recipient: str
) -> bool:
    column = func.lower(User.email) if channel == "email" else User.mobile
    return await session.scalar(select(User.id).where(column == recipient)) is not None


class SignupOTPService:
    @staticmethod
    async def request(
        session: AsyncSession, *, channel: Channel, recipient: str
    ) -> uuid.UUID:
        require_signup(channel)
        challenge_id = uuid.uuid4()
        try:
            normalized = normalize(channel, recipient)
        except ValueError:
            return challenge_id
        async with session.begin():
            await lock_recipient(session, channel, normalized)
            if await account_exists(session, channel, normalized):
                return challenge_id
            now = utcnow()
            recent = (
                select(func.count())
                .select_from(SignupOTPChallenge)
                .where(
                    SignupOTPChallenge.channel == channel,
                    SignupOTPChallenge.recipient == normalized,
                )
            )
            if await session.scalar(
                recent.where(SignupOTPChallenge.created_at > now - OTP_COOLDOWN)
            ):
                return challenge_id
            count = await session.scalar(
                recent.where(SignupOTPChallenge.created_at > now - OTP_WINDOW)
            )
            if count is not None and count >= OTP_MAX_SENDS:
                return challenge_id
            await session.execute(
                update(SignupOTPChallenge)
                .where(
                    SignupOTPChallenge.channel == channel,
                    SignupOTPChallenge.recipient == normalized,
                    SignupOTPChallenge.consumed_at.is_(None),
                )
                .values(
                    consumed_at=now,
                    encrypted_payload=None,
                    delivery_status="failed",
                    lease_until=None,
                )
            )
            code = generate_code()
            session.add(
                SignupOTPChallenge(
                    uuid=challenge_id,
                    channel=channel,
                    recipient=normalized,
                    code_mac=signup_mac(channel, challenge_id, normalized, code),
                    attempts=0,
                    expires_at=now + OTP_TTL,
                    created_at=now,
                    encrypted_payload=signup_cipher(channel).encrypt_token(code),
                    delivery_status="pending",
                    delivery_attempts=0,
                    available_at=now,
                )
            )
        return challenge_id

    @staticmethod
    async def verify(
        session: AsyncSession,
        *,
        channel: Channel,
        recipient: str,
        challenge_id: uuid.UUID,
        code: str,
    ) -> SessionResult:
        require_signup(channel)
        try:
            normalized = normalize(channel, recipient)
        except ValueError as exc:
            raise InvalidSignupOTP() from exc
        result: SessionResult | None = None
        async with session.begin():
            await lock_recipient(session, channel, normalized)
            row = await session.scalar(
                select(SignupOTPChallenge)
                .where(
                    SignupOTPChallenge.uuid == challenge_id,
                    SignupOTPChallenge.channel == channel,
                    SignupOTPChallenge.recipient == normalized,
                )
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            now = utcnow()
            if (
                row is not None
                and row.consumed_at is None
                and row.expires_at > now
                and row.attempts < OTP_MAX_ATTEMPTS
            ):
                row.attempts += 1
                if (
                    len(code) == 6
                    and code.isascii()
                    and code.isdecimal()
                    and hmac.compare_digest(
                        row.code_mac,
                        signup_mac(channel, challenge_id, normalized, code),
                    )
                ):
                    row.consumed_at = now
                    row.encrypted_payload = None
                    if row.delivery_status != "sent":
                        row.delivery_status = "failed"
                    row.lease_until = None
                    # An unrelated email/password signup may race us. A uniqueness
                    # conflict cannot overwrite or activate that existing account.
                    user = await session.scalar(
                        insert(User)
                        .values(
                            email=normalized if channel == "email" else None,
                            mobile=normalized if channel == "mobile" else None,
                            is_email_verified=channel == "email",
                            is_mobile_verified=channel == "mobile",
                            is_staff=False,
                            is_active=True,
                            password_hash=None,
                        )
                        .on_conflict_do_nothing()
                        .returning(User)
                    )
                    if user is not None:
                        result = await SessionService.issue_for_authenticated_user(
                            session,
                            user=user,
                            client_type="browser",
                            verified_channel=channel,
                        )
        if result is None:
            raise InvalidSignupOTP()
        return result
