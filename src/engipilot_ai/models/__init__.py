"""Register CommercePilot's SQLAlchemy models with the shared metadata."""

from engipilot_ai.modules.identity.models import (
    AuthRateBucket,
    AuthSession,
    EmailOTPChallenge,
    MobileOTPChallenge,
    OAuthTransaction,
    OneTimeToken,
    Permission,
    RBACAuditEvent,
    RefreshCredential,
    Role,
    RolePermission,
    SignupOTPChallenge,
    SocialIdentity,
    User,
    UserRole,
)

__all__ = [
    "User",
    "AuthRateBucket",
    "AuthSession",
    "EmailOTPChallenge",
    "MobileOTPChallenge",
    "RefreshCredential",
    "OneTimeToken",
    "OAuthTransaction",
    "SocialIdentity",
    "SignupOTPChallenge",
    "Role",
    "Permission",
    "RolePermission",
    "UserRole",
    "RBACAuditEvent",
]
