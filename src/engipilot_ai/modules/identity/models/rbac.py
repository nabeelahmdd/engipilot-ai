"""Application-neutral roles, permissions and membership constraints."""

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from engipilot_ai.core.db_base import AbstractModel


class Role(AbstractModel):
    __tablename__ = "identity_roles"

    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)


class Permission(AbstractModel):
    __tablename__ = "identity_permissions"

    code: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)


class RolePermission(AbstractModel):
    __tablename__ = "identity_role_permissions"

    role_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("identity_roles.id", ondelete="CASCADE"), nullable=False
    )
    permission_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("identity_permissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    __table_args__ = (
        UniqueConstraint(
            "role_id", "permission_id", name="uq_identity_role_permission"
        ),
    )


class UserRole(AbstractModel):
    __tablename__ = "identity_user_roles"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("identity_roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uq_identity_user_role"),
    )


class RBACAuditEvent(AbstractModel):
    """Audit snapshot survives deletion of role or membership."""

    __tablename__ = "identity_rbac_audit_events"

    operator: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(24), nullable=False)
    role_code: Mapped[str] = mapped_column(String(100), nullable=False)
    subject: Mapped[str] = mapped_column(String(150), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "action IN ('create_role', 'grant_permission', 'revoke_permission', "
            "'grant_role', 'revoke_role')",
            name="ck_identity_rbac_audit_action",
        ),
    )
