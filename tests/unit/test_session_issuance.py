"""Shared session boundary tests; no database or keys are needed."""

import asyncio
from unittest.mock import MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.sessions import (
    AccountDisabled,
    EmailNotVerified,
    SessionService,
)


def test_issuance_requires_caller_transaction() -> None:
    session = MagicMock(spec=AsyncSession)
    session.in_transaction.return_value = False
    with pytest.raises(RuntimeError, match="active transaction"):
        asyncio.run(
            SessionService.issue_for_authenticated_user(
                session, user=User(), client_type="browser"
            )
        )
    session.add.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.parametrize(
    ("active", "verified", "error"),
    [(False, True, AccountDisabled), (True, False, EmailNotVerified)],
)
def test_issuance_rechecks_current_account_state(
    active: bool, verified: bool, error: type[Exception]
) -> None:
    session = MagicMock(spec=AsyncSession)
    session.in_transaction.return_value = True
    user = User(is_active=active, is_email_verified=verified)
    with pytest.raises(error):
        asyncio.run(
            SessionService.issue_for_authenticated_user(
                session, user=user, client_type="browser"
            )
        )
    session.add.assert_not_called()
    session.flush.assert_not_called()
