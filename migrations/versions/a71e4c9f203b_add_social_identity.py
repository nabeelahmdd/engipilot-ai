"""Add provider identities and browser-bound OAuth transactions.

Revision ID: a71e4c9f203b
Revises: f8c29b1d604e
"""

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "a71e4c9f203b"
down_revision: str | Sequence[str] | None = "f8c29b1d604e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def common_columns() -> list[sa.Column[Any]]:
    return [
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
    ]


def upgrade() -> None:
    op.create_table(
        "identity_social_identities",
        *common_columns(),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("provider", "subject", name="uq_social_provider_subject"),
        sa.UniqueConstraint("user_id", "provider", name="uq_social_user_provider"),
        sa.CheckConstraint(
            "provider IN ('google', 'apple', 'github')", name="ck_social_provider"
        ),
    )
    op.create_table(
        "identity_oauth_transactions",
        *common_columns(),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("state_digest", sa.String(64), nullable=False),
        sa.Column("browser_digest", sa.String(64), nullable=False),
        sa.Column("nonce_digest", sa.String(64), nullable=False),
        sa.Column("encrypted_verifier", sa.LargeBinary(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("state_digest"),
        sa.CheckConstraint(
            "provider IN ('google', 'apple', 'github')", name="ck_oauth_provider"
        ),
    )
    op.create_index(
        "ix_oauth_transactions_expiry", "identity_oauth_transactions", ["expires_at"]
    )


def downgrade() -> None:
    op.drop_index(
        "ix_oauth_transactions_expiry", table_name="identity_oauth_transactions"
    )
    op.drop_table("identity_oauth_transactions")
    op.drop_table("identity_social_identities")
