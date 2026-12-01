"""Provider-gated OTP registration endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.core.database import get_db_session
from engipilot_ai.modules.identity.api.v1.mobile_otp_routes import (
    OTPRequest as MobileRequest,
)
from engipilot_ai.modules.identity.api.v1.mobile_otp_routes import (
    OTPVerify as MobileVerify,
)
from engipilot_ai.modules.identity.api.v1.otp_routes import OTPRequest as EmailRequest
from engipilot_ai.modules.identity.api.v1.otp_routes import OTPVerify as EmailVerify
from engipilot_ai.modules.identity.api.v1.rate_limit import limit_public_auth
from engipilot_ai.modules.identity.api.v1.schemas.login import LoginResponse
from engipilot_ai.modules.identity.services.signup_otp import (
    Channel,
    InvalidSignupOTP,
    SignupOTPService,
)

email_signup_router = APIRouter(prefix="/email-otp/register")
mobile_signup_router = APIRouter(prefix="/mobile-otp/register")
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


class SignupRequested(BaseModel):
    challenge_id: UUID
    message: str = "If eligible, a registration code will be sent."


async def request_signup(
    session: AsyncSession, response: Response, channel: Channel, recipient: str
) -> SignupRequested:
    response.headers["Cache-Control"] = "no-store"
    challenge = await SignupOTPService.request(
        session, channel=channel, recipient=recipient
    )
    return SignupRequested(challenge_id=challenge)


async def verify_signup(
    session: AsyncSession,
    response: Response,
    channel: Channel,
    recipient: str,
    challenge_id: UUID,
    code: str,
) -> LoginResponse:
    try:
        result = await SignupOTPService.verify(
            session,
            channel=channel,
            recipient=recipient,
            challenge_id=challenge_id,
            code=code,
        )
    except InvalidSignupOTP as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired registration code",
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


@email_signup_router.post(
    "/request", dependencies=[Depends(limit_public_auth)], status_code=202
)
async def request_email(
    payload: EmailRequest, response: Response, session: DbSession
) -> SignupRequested:
    return await request_signup(session, response, "email", payload.email)


@email_signup_router.post(
    "/verify",
    dependencies=[Depends(limit_public_auth)],
    response_model_exclude_none=True,
    status_code=201,
)
async def verify_email(
    payload: EmailVerify, response: Response, session: DbSession
) -> LoginResponse:
    return await verify_signup(
        session,
        response,
        "email",
        payload.email,
        payload.challenge_id,
        payload.code.get_secret_value(),
    )


@mobile_signup_router.post(
    "/request", dependencies=[Depends(limit_public_auth)], status_code=202
)
async def request_mobile(
    payload: MobileRequest, response: Response, session: DbSession
) -> SignupRequested:
    return await request_signup(session, response, "mobile", payload.mobile)


@mobile_signup_router.post(
    "/verify",
    dependencies=[Depends(limit_public_auth)],
    response_model_exclude_none=True,
    status_code=201,
)
async def verify_mobile(
    payload: MobileVerify, response: Response, session: DbSession
) -> LoginResponse:
    return await verify_signup(
        session,
        response,
        "mobile",
        payload.mobile,
        payload.challenge_id,
        payload.code.get_secret_value(),
    )
