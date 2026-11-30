"""Dispatch encrypted identity emails from PostgreSQL."""

import argparse
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_session_factory
from engipilot_ai.modules.identity.email_payload import (
    get_email_payload_cipher,
)
from engipilot_ai.modules.identity.email_sender import SMTPEmailSender
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.tokens import utcnow

logger = logging.getLogger(__name__)


class EmailSender(Protocol):
    async def send(
        self,
        *,
        recipient: str,
        subject: str,
        body: str,
    ) -> None: ...


@dataclass(frozen=True)
class ClaimedEmail:
    id: int
    recipient: str
    template: str
    payload: bytes
    attempt_count: int
    lease_until: datetime


async def dispatch_one(
    *,
    sender: EmailSender | None = None,
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> bool:
    """Claim, deliver and acknowledge one due email."""

    factory = session_factory if session_factory is not None else get_session_factory()

    # Transaction 1: claim work and release DB locks.
    async with factory() as session:
        async with session.begin():
            record = await IdentityRepository.claim_next_email(
                session,
                utcnow(),
            )

            if record is None:
                return False

            assert record.locked_until is not None

            job = ClaimedEmail(
                id=record.id,
                recipient=record.recipient_email,
                template=record.template,
                payload=record.encrypted_payload,
                attempt_count=record.attempt_count,
                lease_until=record.locked_until,
            )

    success = False
    terminal = False

    try:
        token = get_email_payload_cipher().decrypt_token(job.payload)

        if job.template == "verify_email":
            subject = "Verify your CommercePilot AI email"
            body = (
                "Welcome to CommercePilot AI!\n\n"
                "Use this token to verify your email address:\n\n"
                f"{token}\n\n"
                "If you did not create an account, ignore this email."
            )
        elif job.template == "reset_password":
            subject = "Reset your CommercePilot AI password"
            body = (
                "A password reset was requested for your account.\n\n"
                "Use this token to reset your password:\n\n"
                f"{token}\n\n"
                f"This token expires in {get_settings().password_reset_minutes} "
                "minutes. If you did not request a reset, ignore this email."
            )
        elif job.template == "login_email_otp":
            code, expires = token.split(":")
            if utcnow().timestamp() >= int(expires):
                terminal = True
                raise ValueError("Expired email OTP delivery")
            subject = "Your CommercePilot AI sign-in code"
            body = (
                f"Your sign-in code is {code}.\n\n"
                "It expires five minutes after the request. "
                "Never share this code. If you did not request it, ignore this email."
            )
        else:
            raise ValueError("Unsupported email template")

        await (sender or SMTPEmailSender()).send(
            recipient=job.recipient,
            subject=subject,
            body=body,
        )

        success = True

    except Exception as exc:
        # Never log encrypted payloads or raw verification tokens.
        logger.warning(
            "Email job %s failed: %s",
            job.id,
            type(exc).__name__,
        )

    # Transaction 2: acknowledge the result.
    async with factory() as session:
        async with session.begin():
            acknowledged = await IdentityRepository.finish_email(
                session,
                email_id=job.id,
                lease_until=job.lease_until,
                attempt_count=job.attempt_count,
                success=success,
                terminal=terminal,
            )

            if not acknowledged:
                logger.warning(
                    "Email job %s lease is no longer current",
                    job.id,
                )

    return True


async def dispatch_pending() -> int:
    """Process currently available jobs and then exit."""
    processed = 0

    while await dispatch_one():
        processed += 1

    return processed


async def run_worker(*, poll_seconds: float | None = None) -> None:
    """Continuously dispatch queued emails in a dedicated process."""
    interval = (
        poll_seconds
        if poll_seconds is not None
        else get_settings().email_worker_poll_seconds
    )
    if interval <= 0:
        raise ValueError("Poll interval must be positive")

    logger.info("Identity email worker started (poll every %s seconds)", interval)

    while True:
        processed = await dispatch_pending()
        if processed == 0:
            await asyncio.sleep(interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="CommercePilot email worker")
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Keep polling for new messages until stopped",
    )
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, get_settings().log_level))

    try:
        if args.loop:
            asyncio.run(run_worker())
        else:
            count = asyncio.run(dispatch_pending())
            print(f"Processed {count} email jobs")
    except KeyboardInterrupt:
        logger.info("Identity email worker stopped")


if __name__ == "__main__":
    main()
