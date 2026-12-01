"""Public ORM models from the Identity module."""

from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.email_otp import EmailOTPChallenge
from engipilot_ai.modules.identity.models.mobile_otp import MobileOTPChallenge
from engipilot_ai.modules.identity.models.one_time_token import OneTimeToken
from engipilot_ai.modules.identity.models.rate_bucket import AuthRateBucket
from engipilot_ai.modules.identity.models.rbac import (
    Permission,
    RBACAuditEvent,
    Role,
    RolePermission,
    UserRole,
)
from engipilot_ai.modules.identity.models.refresh_credential import (
    RefreshCredential,
)
from engipilot_ai.modules.identity.models.signup_otp import SignupOTPChallenge
from engipilot_ai.modules.identity.models.social import OAuthTransaction, SocialIdentity
from engipilot_ai.modules.identity.models.user import User

from .email_outbox import EmailOutbox

__all__ = [
    "User",
    "AuthSession",
    "RefreshCredential",
    "OneTimeToken",
    "EmailOutbox",
    "EmailOTPChallenge",
    "MobileOTPChallenge",
    "AuthRateBucket",
    "OAuthTransaction",
    "SocialIdentity",
    "SignupOTPChallenge",
    "Role",
    "Permission",
    "RolePermission",
    "UserRole",
    "RBACAuditEvent",
]
