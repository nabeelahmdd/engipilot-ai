"""Google login and explicit linking API; browser callback posts code/state."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_db_session
from engipilot_ai.modules.identity.api.v1.dependencies import AuthClaims
from engipilot_ai.modules.identity.api.v1.rate_limit import limit_public_auth
from engipilot_ai.modules.identity.api.v1.schemas.login import LoginResponse
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationRejected,
)
from engipilot_ai.modules.identity.social.google import InvalidGoogleIdentity
from engipilot_ai.modules.identity.social.google_service import (
    GoogleStart,
    begin_google,
    begin_link,
    finish_link,
    google_login,
)
from engipilot_ai.modules.identity.social.transactions import (
    OAUTH_TTL_SECONDS,
    InvalidOAuthTransaction,
)

router = APIRouter(prefix="/google")
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
BrowserCookie = Annotated[str | None, Cookie(alias="cp_google_flow")]


class StartResponse(BaseModel):
    authorization_url: str


class CallbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: SecretStr
    state: str = Field(min_length=1, max_length=128)


class LinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: SecretStr


def failure() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Google authentication could not be completed",
        headers={"Cache-Control": "no-store"},
    )


def start_response(response: Response, result: GoogleStart) -> StartResponse:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.set_cookie(
        key="cp_google_flow",
        value=result.browser_secret,
        max_age=OAUTH_TTL_SECONDS,
        path="/api/v1/auth/google",
        httponly=True,
        secure=get_settings().app_env in ("staging", "production"),
        samesite="lax",
    )
    return StartResponse(authorization_url=result.url)


def clear_flow(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.delete_cookie(
        key="cp_google_flow",
        path="/api/v1/auth/google",
        httponly=True,
        secure=get_settings().app_env in ("staging", "production"),
        samesite="lax",
    )


@router.post("/start", dependencies=[Depends(limit_public_auth)])
async def start(response: Response, session: DbSession) -> StartResponse:
    return start_response(response, await begin_google(session))


@router.post(
    "/callback",
    dependencies=[Depends(limit_public_auth)],
    response_model=LoginResponse,
)
async def callback(
    payload: CallbackRequest,
    response: Response,
    session: DbSession,
    browser: BrowserCookie = None,
) -> LoginResponse:
    try:
        result = await google_login(
            session,
            code=payload.code.get_secret_value(),
            state=payload.state,
            browser_secret=browser or "",
        )
    except (InvalidGoogleIdentity, InvalidOAuthTransaction) as exc:
        raise failure() from exc
    clear_flow(response)
    settings = get_settings()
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


@router.post("/link/start", dependencies=[Depends(limit_public_auth)])
async def link_start(
    payload: LinkRequest, response: Response, session: DbSession, claims: AuthClaims
) -> StartResponse:
    try:
        result = await begin_link(
            session, claims=claims, password=payload.password.get_secret_value()
        )
    except (InvalidGoogleIdentity, AuthenticationRejected) as exc:
        raise failure() from exc
    return start_response(response, result)


@router.post(
    "/link/callback", dependencies=[Depends(limit_public_auth)], status_code=204
)
async def link_callback(
    payload: CallbackRequest,
    response: Response,
    session: DbSession,
    claims: AuthClaims,
    browser: BrowserCookie = None,
) -> None:
    try:
        await finish_link(
            session,
            claims=claims,
            code=payload.code.get_secret_value(),
            state=payload.state,
            browser_secret=browser or "",
        )
    except (
        InvalidGoogleIdentity,
        InvalidOAuthTransaction,
        AuthenticationRejected,
    ) as exc:
        raise failure() from exc
    clear_flow(response)
