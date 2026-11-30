"""Queries for email OTP; caller holds the account row lock."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.modules.identity.models.email_otp import EmailOTPChallenge
from engipilot_ai.modules.identity.models.email_outbox import EmailOutbox


class EmailOTPRepository:
    @staticmethod
    async def recent_count(
        session: AsyncSession, user_id: int, since: datetime
    ) -> int:
        return (
            await session.scalar(
                select(func.count())
                .select_from(EmailOTPChallenge)
                .where(
                    EmailOTPChallenge.user_id == user_id,
                    EmailOTPChallenge.created_at > since,
                )
            )
            or 0
        )

    @staticmethod
    async def get_challenge(
        session: AsyncSession, user_id: int, challenge_id: UUID
    ) -> EmailOTPChallenge | None:
        return await session.scalar(
            select(EmailOTPChallenge)
            .where(
                EmailOTPChallenge.user_id == user_id,
                EmailOTPChallenge.uuid == challenge_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    @staticmethod
    async def supersede(
        session: AsyncSession, user_id: int, now: datetime
    ) -> None:
        await session.execute(
            update(EmailOTPChallenge)
            .where(
                EmailOTPChallenge.user_id == user_id,
                EmailOTPChallenge.consumed_at.is_(None),
            )
            .values(consumed_at=now)
        )
        await session.execute(
            update(EmailOutbox)
            .where(
                EmailOutbox.user_id == user_id,
                EmailOutbox.template == "login_email_otp",
                EmailOutbox.status == "pending",
            )
            .values(status="failed")
        )
