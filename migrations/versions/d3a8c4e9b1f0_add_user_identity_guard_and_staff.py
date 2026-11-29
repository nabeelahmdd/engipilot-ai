"""Add portable staff flag and require a user login identifier.

Revision ID: d3a8c4e9b1f0
Revises: c79e25a7fd46

This additive migration will refuse to proceed when existing user rows have
neither a nonblank email nor a nonblank mobile. Review such records rather
than deleting or rewriting them automatically.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d3a8c4e9b1f0"
down_revision: str | Sequence[str] | None = "c79e25a7fd46"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_staff",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_users_has_identifier",
        "users",
        "(email IS NOT NULL AND length(btrim(email)) > 0) "
        "OR (mobile IS NOT NULL AND length(btrim(mobile)) > 0)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_users_has_identifier", "users", type_="check"
    )
    op.drop_column("users", "is_staff")
