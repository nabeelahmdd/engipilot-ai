"""Mobile OTP challenges with durable encrypted SMS delivery."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from engipilot_ai.core.db_base import AbstractModel


class MobileOTPChallenge(AbstractModel):
    __tablename__ = "identity_mobile_otp_challenges"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    recipient: Mapped[str] = mapped_column(String(20), nullable=False)
    code_mac: Mapped[str] = mapped_column(String(64), nullable=False)
    auth_version: Mapped[int] = mapped_column(Integer, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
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
        CheckConstraint("attempts BETWEEN 0 AND 5", name="ck_mobile_otp_attempts"),
        CheckConstraint(
            "delivery_attempts BETWEEN 0 AND 3", name="ck_mobile_otp_delivery_attempts"
        ),
        CheckConstraint(
            "delivery_status IN ('pending', 'processing', 'sent', 'failed')",
            name="ck_mobile_otp_delivery_status",
        ),
        Index("ix_mobile_otp_user_created", "user_id", "created_at"),
        Index("ix_mobile_otp_delivery", "delivery_status", "available_at"),
    )
