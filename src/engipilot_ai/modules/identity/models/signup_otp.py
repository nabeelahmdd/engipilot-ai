"""Pre-account signup proof and durable delivery records."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    LargeBinary,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from engipilot_ai.core.db_base import AbstractModel


class SignupOTPChallenge(AbstractModel):
    __tablename__ = "identity_signup_otp_challenges"

    channel: Mapped[str] = mapped_column(String(8), nullable=False)
    recipient: Mapped[str] = mapped_column(String(320), nullable=False)
    code_mac: Mapped[str] = mapped_column(String(64), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    encrypted_payload: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    delivery_status: Mapped[str] = mapped_column(String(16), nullable=False)
    delivery_attempts: Mapped[int] = mapped_column(Integer, nullable=False)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    lease_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        CheckConstraint("channel IN ('email', 'mobile')", name="ck_signup_otp_channel"),
        CheckConstraint("attempts BETWEEN 0 AND 5", name="ck_signup_otp_attempts"),
        CheckConstraint(
            "delivery_attempts BETWEEN 0 AND 3", name="ck_signup_otp_delivery_attempts"
        ),
        CheckConstraint(
            "delivery_status IN ('pending', 'processing', 'sent', 'failed')",
            name="ck_signup_otp_delivery_status",
        ),
        Index("ix_signup_otp_recipient_created", "channel", "recipient", "created_at"),
        Index("ix_signup_otp_delivery", "delivery_status", "available_at"),
    )
