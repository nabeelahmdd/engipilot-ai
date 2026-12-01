"""Verify the current CommercePilot identity model registry."""

from sqlalchemy import inspect

import engipilot_ai.models  # noqa: F401
from engipilot_ai.core.db_base import Base
from engipilot_ai.modules.identity.models.user import User


def test_identity_models_are_registered() -> None:
    expected_tables = {
        "users",
        "auth_sessions",
        "refresh_credentials",
        "identity_one_time_tokens",
        "identity_email_outbox",
        "identity_rate_buckets",
        "identity_email_otp_challenges",
        "identity_mobile_otp_challenges",
        "identity_oauth_transactions",
        "identity_social_identities",
        "identity_signup_otp_challenges",
        "identity_roles",
        "identity_permissions",
        "identity_role_permissions",
        "identity_user_roles",
        "identity_rbac_audit_events",
    }
    assert expected_tables == set(Base.metadata.tables)


def test_orm_relationships_resolve_without_legacy_domains() -> None:
    Base.registry.configure()
    mapper = inspect(User)
    assert "owned_organizations" not in mapper.relationships
    assert "organization_memberships" not in mapper.relationships
