"""Add pre-account OTP signup challenges.

Revision ID: b82f5da031ec
Revises: a71e4c9f203b
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b82f5da031ec"
down_revision: str | Sequence[str] | None = "a71e4c9f203b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "identity_signup_otp_challenges",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("uuid", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("channel", sa.String(8), nullable=False),
        sa.Column("recipient", sa.String(320), nullable=False),
        sa.Column("code_mac", sa.String(64), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("encrypted_payload", sa.LargeBinary(), nullable=True),
        sa.Column("delivery_status", sa.String(16), nullable=False),
        sa.Column("delivery_attempts", sa.Integer(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.CheckConstraint(
            "channel IN ('email', 'mobile')", name="ck_signup_otp_channel"
        ),
        sa.CheckConstraint("attempts BETWEEN 0 AND 5", name="ck_signup_otp_attempts"),
        sa.CheckConstraint(
            "delivery_attempts BETWEEN 0 AND 3", name="ck_signup_otp_delivery_attempts"
        ),
        sa.CheckConstraint(
            "delivery_status IN ('pending', 'processing', 'sent', 'failed')",
            name="ck_signup_otp_delivery_status",
        ),
    )
    op.create_index(
        "ix_signup_otp_recipient_created",
        "identity_signup_otp_challenges",
        ["channel", "recipient", "created_at"],
    )
    op.create_index(
        "ix_signup_otp_delivery",
        "identity_signup_otp_challenges",
        ["delivery_status", "available_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_signup_otp_delivery", table_name="identity_signup_otp_challenges")
    op.drop_index(
        "ix_signup_otp_recipient_created", table_name="identity_signup_otp_challenges"
    )
    op.drop_table("identity_signup_otp_challenges")
