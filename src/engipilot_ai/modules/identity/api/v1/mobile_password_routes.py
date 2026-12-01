"""Optional mobile/password browser login."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_db_session
from engipilot_ai.modules.identity.api.v1.rate_limit import limit_public_auth
from engipilot_ai.modules.identity.api.v1.schemas.login import (
    LoginResponse,
    MobileLoginRequest,
)
from engipilot_ai.modules.identity.services.login import (
    AccountDisabled,
    InvalidCredentials,
    LoginService,
    MobileNotVerified,
)

router = APIRouter()
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


@router.post(
    "/mobile-password/login",
    dependencies=[Depends(limit_public_auth)],
    response_model=LoginResponse,
    response_model_exclude_none=True,
)
async def login_mobile(
    payload: MobileLoginRequest, response: Response, session: DbSession
) -> LoginResponse:
    try:
        result = await LoginService.login_mobile(
            session,
            mobile=payload.mobile,
            password=payload.password.get_secret_value(),
            client_type="browser",
        )
    except (InvalidCredentials, AccountDisabled, MobileNotVerified) as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid mobile number or password",
            headers={"Cache-Control": "no-store"},
        ) from exc

    settings = get_settings()
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.set_cookie(
        key="cp_refresh",
        value=result.refresh_token,
        max_age=settings.refresh_session_days * 86400,
        path="/api/v1/auth",
        httponly=True,
        secure=settings.app_env in ("staging", "production"),
        samesite="lax",
    )
    return LoginResponse(
        user_uuid=result.user_uuid,
        session_uuid=result.session_uuid,
        access_token=result.access_token,
        expires_in=result.expires_in,
        csrf_token=result.csrf_token,
    )
