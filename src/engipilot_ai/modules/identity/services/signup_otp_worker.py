"""Deliver encrypted, expiring signup codes without creating accounts."""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_session_factory
from engipilot_ai.modules.identity.email_sender import SMTPEmailSender
from engipilot_ai.modules.identity.models.signup_otp import SignupOTPChallenge
from engipilot_ai.modules.identity.services.email_dispatcher import EmailSender
from engipilot_ai.modules.identity.services.signup_otp import Channel, signup_cipher
from engipilot_ai.modules.identity.sms_sender import SMSSender, TwilioSMSSender
from engipilot_ai.modules.identity.tokens import utcnow

logger = logging.getLogger(__name__)


async def dispatch_one(
    *,
    email_sender: EmailSender | None = None,
    sms_sender: SMSSender | None = None,
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> bool:
    settings = get_settings()
    channels: list[Channel] = []
    if settings.auth.public_registration:
        if settings.auth.email_otp:
            channels.append("email")
        if settings.auth.mobile_otp:
            channels.append("mobile")
    if not channels:
        return False
    factory = session_factory or get_session_factory()
    now = utcnow()
    lease = now + timedelta(seconds=30)
    async with factory() as session, session.begin():
        await session.execute(
            update(SignupOTPChallenge)
            .where(
                SignupOTPChallenge.delivery_status.in_(("pending", "processing")),
                or_(
                    SignupOTPChallenge.expires_at <= now,
                    SignupOTPChallenge.consumed_at.is_not(None),
                    (SignupOTPChallenge.delivery_attempts >= 3)
                    & (SignupOTPChallenge.lease_until <= now),
                ),
            )
            .values(delivery_status="failed", encrypted_payload=None, lease_until=None)
        )
        job = await session.scalar(
            select(SignupOTPChallenge)
            .where(
                SignupOTPChallenge.channel.in_(channels),
                SignupOTPChallenge.expires_at > now,
                SignupOTPChallenge.consumed_at.is_(None),
                SignupOTPChallenge.encrypted_payload.is_not(None),
                SignupOTPChallenge.delivery_attempts < 3,
                SignupOTPChallenge.available_at <= now,
                or_(
                    SignupOTPChallenge.delivery_status == "pending",
                    (SignupOTPChallenge.delivery_status == "processing")
                    & (SignupOTPChallenge.lease_until <= now),
                ),
            )
            .order_by(SignupOTPChallenge.available_at, SignupOTPChallenge.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return False
        job.delivery_status = "processing"
        job.lease_until = lease
        job.delivery_attempts += 1
        job_id = job.id
        channel: Channel = "email" if job.channel == "email" else "mobile"
        recipient = job.recipient
        payload = job.encrypted_payload
        expiry = job.expires_at
        attempts = job.delivery_attempts

    success = False
    try:
        if payload is not None and utcnow() < expiry:
            code = signup_cipher(channel).decrypt_token(payload)
            if channel == "email":
                if settings.app_env == "test" and email_sender is None:
                    raise RuntimeError("Real email disabled in test")
                await (email_sender or SMTPEmailSender()).send(
                    recipient=recipient,
                    subject="Verify your registration code",
                    body=f"Your registration code is {code}. Never share it.",
                )
            else:
                await (sms_sender or TwilioSMSSender()).send(
                    recipient=recipient, code=code
                )
            success = True
    except Exception as exc:
        logger.warning("Signup OTP job %s failed: %s", job_id, type(exc).__name__)

    terminal = success or attempts >= 3 or utcnow() >= expiry
    async with factory() as session, session.begin():
        await session.execute(
            update(SignupOTPChallenge)
            .where(
                SignupOTPChallenge.id == job_id,
                SignupOTPChallenge.delivery_status == "processing",
                SignupOTPChallenge.lease_until == lease,
                SignupOTPChallenge.consumed_at.is_(None),
            )
            .values(
                delivery_status=(
                    "sent" if success else "failed" if terminal else "pending"
                ),
                encrypted_payload=None if terminal else payload,
                lease_until=None,
                available_at=utcnow() + timedelta(seconds=30 * attempts),
            )
        )
    return True


async def run_worker() -> None:
    settings = get_settings()
    if not settings.auth.public_registration or not (
        settings.auth.email_otp or settings.auth.mobile_otp
    ):
        raise RuntimeError("OTP registration disabled")
    settings.validate_auth_runtime()
    while True:
        if not await dispatch_one():
            await asyncio.sleep(2)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker())
