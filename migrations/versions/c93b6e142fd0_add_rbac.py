"""Add normalized identity role and permission relationships.

Revision ID: c93b6e142fd0
Revises: b82f5da031ec
"""

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "c93b6e142fd0"
down_revision: str | Sequence[str] | None = "b82f5da031ec"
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
    for table, length in (("identity_roles", 100), ("identity_permissions", 150)):
        op.create_table(
            table,
            *common_columns(),
            sa.Column("code", sa.String(length), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("uuid"),
            sa.UniqueConstraint("code"),
        )
    op.create_table(
        "identity_role_permissions",
        *common_columns(),
        sa.Column("role_id", sa.BigInteger(), nullable=False),
        sa.Column("permission_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"], ["identity_roles.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["permission_id"], ["identity_permissions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint(
            "role_id", "permission_id", name="uq_identity_role_permission"
        ),
    )
    op.create_index(
        "ix_identity_role_permissions_permission_id",
        "identity_role_permissions",
        ["permission_id"],
    )
    op.create_table(
        "identity_user_roles",
        *common_columns(),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("role_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["role_id"], ["identity_roles.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("user_id", "role_id", name="uq_identity_user_role"),
    )
    op.create_index("ix_identity_user_roles_role_id", "identity_user_roles", ["role_id"])


def downgrade() -> None:
    op.drop_table("identity_user_roles")
    op.drop_table("identity_role_permissions")
    op.drop_table("identity_permissions")
    op.drop_table("identity_roles")
