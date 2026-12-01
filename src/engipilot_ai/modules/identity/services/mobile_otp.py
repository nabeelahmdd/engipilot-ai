"""Existing verified-mobile login with durable SMS delivery."""

import hmac
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.account_policy import (
    has_verified_mobile,
    normalize_mobile,
)
from engipilot_ai.modules.identity.email_payload import EmailPayloadCipher
from engipilot_ai.modules.identity.features import require_mobile_otp
from engipilot_ai.modules.identity.models.mobile_otp import MobileOTPChallenge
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
from engipilot_ai.modules.identity.services.sessions import (
    SessionResult,
    SessionService,
)
from engipilot_ai.modules.identity.tokens import utcnow


class InvalidMobileOTP(Exception):
    """Invalid or unavailable mobile login challenge."""


def sms_cipher() -> EmailPayloadCipher:
    key = get_settings().sms_outbox_key
    if key is None:
        raise RuntimeError("SMS_OUTBOX_KEY is required")
    return EmailPayloadCipher(key.get_secret_value())


def code_mac(challenge_id: uuid.UUID, mobile: str, version: int, code: str) -> str:
    key = get_settings().mobile_otp_hmac_key
    if key is None:
        raise RuntimeError("MOBILE_OTP_HMAC_KEY is required")
    return otp_mac(
        key.get_secret_value(), "mobile", challenge_id, mobile, version, code
    )


async def locked_user(session: AsyncSession, mobile: str) -> User | None:
    return await session.scalar(
        select(User)
        .where(User.mobile == mobile)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


class MobileOTPService:
    @staticmethod
    async def request(session: AsyncSession, *, mobile: str) -> uuid.UUID:
        require_mobile_otp()
        challenge_id = uuid.uuid4()
        try:
            normalized = normalize_mobile(mobile)
        except ValueError:
            return challenge_id

        async with session.begin():
            user = await locked_user(session, normalized)
            if user is None or not user.is_active or not has_verified_mobile(user):
                return challenge_id
            now = utcnow()
            recent = (
                select(func.count())
                .select_from(MobileOTPChallenge)
                .where(MobileOTPChallenge.user_id == user.id)
            )
            if await session.scalar(
                recent.where(MobileOTPChallenge.created_at > now - OTP_COOLDOWN)
            ):
                return challenge_id
            count = await session.scalar(
                recent.where(MobileOTPChallenge.created_at > now - OTP_WINDOW)
            )
            if count is not None and count >= OTP_MAX_SENDS:
                return challenge_id
            await session.execute(
                update(MobileOTPChallenge)
                .where(
                    MobileOTPChallenge.user_id == user.id,
                    MobileOTPChallenge.consumed_at.is_(None),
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
                MobileOTPChallenge(
                    uuid=challenge_id,
                    user_id=user.id,
                    recipient=normalized,
                    code_mac=code_mac(
                        challenge_id, normalized, user.auth_version, code
                    ),
                    auth_version=user.auth_version,
                    attempts=0,
                    expires_at=now + OTP_TTL,
                    created_at=now,
                    encrypted_payload=sms_cipher().encrypt_token(code),
                    delivery_status="pending",
                    delivery_attempts=0,
                    available_at=now,
                )
            )
        return challenge_id

    @staticmethod
    async def verify(
        session: AsyncSession, *, mobile: str, challenge_id: uuid.UUID, code: str
    ) -> SessionResult:
        require_mobile_otp()
        try:
            normalized = normalize_mobile(mobile)
        except ValueError as exc:
            raise InvalidMobileOTP() from exc

        result: SessionResult | None = None
        async with session.begin():
            user = await locked_user(session, normalized)
            if user is not None and user.is_active and has_verified_mobile(user):
                challenge = await session.scalar(
                    select(MobileOTPChallenge)
                    .where(
                        MobileOTPChallenge.user_id == user.id,
                        MobileOTPChallenge.uuid == challenge_id,
                    )
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                now = utcnow()
                if (
                    challenge is not None
                    and challenge.consumed_at is None
                    and challenge.expires_at > now
                    and challenge.attempts < OTP_MAX_ATTEMPTS
                    and challenge.auth_version == user.auth_version
                    and challenge.recipient == normalized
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
                        challenge.encrypted_payload = None
                        result = await SessionService.issue_for_authenticated_user(
                            session,
                            user=user,
                            client_type="browser",
                            verified_channel="mobile",
                        )
        if result is None:
            raise InvalidMobileOTP()
        return result
