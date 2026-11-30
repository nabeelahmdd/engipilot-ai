"""Deliver queued SMS challenges with expiring leases and bounded retry."""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_session_factory
from engipilot_ai.modules.identity.models.mobile_otp import MobileOTPChallenge
from engipilot_ai.modules.identity.services.mobile_otp import sms_cipher
from engipilot_ai.modules.identity.sms_sender import SMSSender, TwilioSMSSender
from engipilot_ai.modules.identity.tokens import utcnow

logger = logging.getLogger(__name__)


async def dispatch_one(
    *,
    sender: SMSSender | None = None,
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> bool:
    if not get_settings().auth.mobile_otp:
        return False
    factory = session_factory or get_session_factory()
    now = utcnow()
    lease = now + timedelta(seconds=30)
    async with factory() as session, session.begin():
        await session.execute(
            update(MobileOTPChallenge)
            .where(
                MobileOTPChallenge.delivery_status.in_(("pending", "processing")),
                or_(
                    MobileOTPChallenge.expires_at <= now,
                    MobileOTPChallenge.consumed_at.is_not(None),
                    (MobileOTPChallenge.delivery_attempts >= 3)
                    & (MobileOTPChallenge.lease_until <= now),
                ),
            )
            .values(
                delivery_status="failed", encrypted_payload=None, lease_until=None
            )
        )
        job = await session.scalar(
            select(MobileOTPChallenge)
            .where(
                MobileOTPChallenge.expires_at > now,
                MobileOTPChallenge.consumed_at.is_(None),
                MobileOTPChallenge.encrypted_payload.is_not(None),
                MobileOTPChallenge.delivery_attempts < 3,
                MobileOTPChallenge.available_at <= now,
                or_(
                    MobileOTPChallenge.delivery_status == "pending",
                    (MobileOTPChallenge.delivery_status == "processing")
                    & (MobileOTPChallenge.lease_until <= now),
                ),
            )
            .order_by(MobileOTPChallenge.available_at, MobileOTPChallenge.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return False
        job.delivery_status = "processing"
        job.lease_until = lease
        job.delivery_attempts += 1
        job_id = job.id
        recipient = job.recipient
        payload = job.encrypted_payload
        expiry = job.expires_at
        attempts = job.delivery_attempts

    success = False
    try:
        if payload is not None and utcnow() < expiry:
            code = sms_cipher().decrypt_token(payload)
            await (sender or TwilioSMSSender()).send(recipient=recipient, code=code)
            success = True
    except Exception as exc:
        logger.warning("SMS job %s failed: %s", job_id, type(exc).__name__)

    terminal = success or attempts >= 3 or utcnow() >= expiry
    async with factory() as session, session.begin():
        await session.execute(
            update(MobileOTPChallenge)
            .where(
                MobileOTPChallenge.id == job_id,
                MobileOTPChallenge.delivery_status == "processing",
                MobileOTPChallenge.lease_until == lease,
                MobileOTPChallenge.consumed_at.is_(None),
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
    if not settings.auth.mobile_otp:
        raise RuntimeError("Mobile OTP is disabled")
    settings.validate_mobile_otp_runtime()
    while True:
        if not await dispatch_one():
            await asyncio.sleep(2)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker())
