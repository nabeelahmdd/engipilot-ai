"""Provider identities and expiring, single-use OAuth transactions."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from engipilot_ai.core.db_base import AbstractModel


class SocialIdentity(AbstractModel):
    __tablename__ = "identity_social_identities"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(16), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)

    __table_args__ = (
        UniqueConstraint("provider", "subject", name="uq_social_provider_subject"),
        UniqueConstraint("user_id", "provider", name="uq_social_user_provider"),
        CheckConstraint(
            "provider IN ('google', 'apple', 'github')", name="ck_social_provider"
        ),
    )


class OAuthTransaction(AbstractModel):
    __tablename__ = "identity_oauth_transactions"

    provider: Mapped[str] = mapped_column(String(16), nullable=False)
    state_digest: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    browser_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    nonce_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    encrypted_verifier: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "provider IN ('google', 'apple', 'github')", name="ck_oauth_provider"
        ),
        Index("ix_oauth_transactions_expiry", "expires_at"),
    )
