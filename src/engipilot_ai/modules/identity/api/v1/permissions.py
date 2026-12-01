"""Reusable FastAPI permission dependency factory."""

from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.database import get_db_session
from engipilot_ai.modules.identity.api.v1.dependencies import AuthClaims
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationRejected,
)
from engipilot_ai.modules.identity.services.authorization import (
    PermissionDenied,
    require_permission,
    validate_permission_code,
)


def permission_required(code: str) -> Callable[..., Coroutine[Any, Any, User]]:
    validate_permission_code(code)

    async def dependency(
        claims: AuthClaims,
        session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> User:
        try:
            return await require_permission(session, claims, code)
        except AuthenticationRejected as exc:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired access token",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        except PermissionDenied as exc:
            raise HTTPException(status_code=403, detail="Permission denied") from exc

    return dependency
