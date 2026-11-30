"""Optional email OTP HTTP routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_db_session
from engipilot_ai.modules.identity.api.v1.rate_limit import limit_public_auth
from engipilot_ai.modules.identity.api.v1.schemas.login import LoginResponse
from engipilot_ai.modules.identity.services.email_otp import (
    EmailOTPService,
    InvalidEmailOTP,
)

router = APIRouter()
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


class OTPRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=1, max_length=320)


class OTPRequested(BaseModel):
    challenge_id: UUID
    message: str = "If eligible, a sign-in code will be sent."


class OTPVerify(OTPRequest):
    challenge_id: UUID
    code: SecretStr


@router.post(
    "/email-otp/request",
    dependencies=[Depends(limit_public_auth)],
    response_model=OTPRequested,
    status_code=202,
)
async def request_otp(
    payload: OTPRequest, response: Response, session: DbSession
) -> OTPRequested:
    response.headers["Cache-Control"] = "no-store"
    return OTPRequested(
        challenge_id=await EmailOTPService.request(session, email=payload.email)
    )


@router.post(
    "/email-otp/verify",
    dependencies=[Depends(limit_public_auth)],
    response_model=LoginResponse,
    response_model_exclude_none=True,
)
async def verify_otp(
    payload: OTPVerify, response: Response, session: DbSession
) -> LoginResponse:
    try:
        result = await EmailOTPService.verify(
            session,
            email=payload.email,
            challenge_id=payload.challenge_id,
            code=payload.code.get_secret_value(),
        )
    except InvalidEmailOTP as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired sign-in code",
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
