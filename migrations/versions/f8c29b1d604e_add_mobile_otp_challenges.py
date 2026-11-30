"""Add mobile login OTP challenges.

Revision ID: f8c29b1d604e
Revises: e4b7c1a903d2
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f8c29b1d604e"
down_revision: str | Sequence[str] | None = "e4b7c1a903d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "identity_mobile_otp_challenges",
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
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("recipient", sa.String(20), nullable=False),
        sa.Column("code_mac", sa.String(64), nullable=False),
        sa.Column("auth_version", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("encrypted_payload", sa.LargeBinary(), nullable=True),
        sa.Column("delivery_status", sa.String(16), nullable=False),
        sa.Column("delivery_attempts", sa.Integer(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("attempts BETWEEN 0 AND 5", name="ck_mobile_otp_attempts"),
        sa.CheckConstraint(
            "delivery_attempts BETWEEN 0 AND 3", name="ck_mobile_otp_delivery_attempts"
        ),
        sa.CheckConstraint(
            "delivery_status IN ('pending', 'processing', 'sent', 'failed')",
            name="ck_mobile_otp_delivery_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
    )
    op.create_index(
        "ix_mobile_otp_user_created",
        "identity_mobile_otp_challenges",
        ["user_id", "created_at"],
    )
    op.create_index(
        "ix_mobile_otp_delivery",
        "identity_mobile_otp_challenges",
        ["delivery_status", "available_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_mobile_otp_delivery", table_name="identity_mobile_otp_challenges"
    )
    op.drop_index(
        "ix_mobile_otp_user_created", table_name="identity_mobile_otp_challenges"
    )
    op.drop_table("identity_mobile_otp_challenges")
