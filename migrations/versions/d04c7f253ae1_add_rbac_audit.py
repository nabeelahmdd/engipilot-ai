"""Add transactional role-change audit snapshots.

Revision ID: d04c7f253ae1
Revises: c93b6e142fd0
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d04c7f253ae1"
down_revision: str | Sequence[str] | None = "c93b6e142fd0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "identity_rbac_audit_events",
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
        sa.Column("operator", sa.String(100), nullable=False),
        sa.Column("action", sa.String(24), nullable=False),
        sa.Column("role_code", sa.String(100), nullable=False),
        sa.Column("subject", sa.String(150), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.CheckConstraint(
            "action IN ('create_role', 'grant_permission', 'revoke_permission', "
            "'grant_role', 'revoke_role')",
            name="ck_identity_rbac_audit_action",
        ),
    )


def downgrade() -> None:
    op.drop_table("identity_rbac_audit_events")
