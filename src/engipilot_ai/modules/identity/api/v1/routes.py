"""Identity API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import AuthFeatures, get_settings
from engipilot_ai.core.database import get_db_session
from engipilot_ai.modules.identity.api.v1.capabilities import (
    build_capabilities_router,
)
from engipilot_ai.modules.identity.api.v1.dependencies import AuthClaims
from engipilot_ai.modules.identity.api.v1.google_routes import router as google_router
from engipilot_ai.modules.identity.api.v1.mobile_otp_routes import (
    router as mobile_otp_router,
)
from engipilot_ai.modules.identity.api.v1.mobile_password_routes import (
    router as mobile_password_router,
)
from engipilot_ai.modules.identity.api.v1.otp_routes import router as otp_router
from engipilot_ai.modules.identity.api.v1.rate_limit import limit_public_auth
from engipilot_ai.modules.identity.api.v1.schemas.change_password import (
    ChangePasswordRequest,
)
from engipilot_ai.modules.identity.api.v1.schemas.login import (
    LoginRequest,
    LoginResponse,
)
from engipilot_ai.modules.identity.api.v1.schemas.password_recovery import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
)
from engipilot_ai.modules.identity.api.v1.schemas.profile import (
    ProfileResponse,
    UpdateProfileRequest,
)
from engipilot_ai.modules.identity.api.v1.schemas.refresh import RefreshResponse
from engipilot_ai.modules.identity.api.v1.schemas.registration import (
    RegisterRequest,
    RegisterResponse,
)
from engipilot_ai.modules.identity.api.v1.schemas.resend_verification import (
    ResendVerificationRequest,
    ResendVerificationResponse,
)
from engipilot_ai.modules.identity.api.v1.schemas.verification import (
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from engipilot_ai.modules.identity.api.v1.signup_otp_routes import (
    email_signup_router,
    mobile_signup_router,
)
from engipilot_ai.modules.identity.services import (
    AccountDisabled,
    EmailAlreadyRegistered,
    EmailNotVerified,
    InvalidCredentials,
    InvalidRegistrationData,
    LoginService,
    RegistrationService,
)
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationRejected,
    AuthenticationService,
)
from engipilot_ai.modules.identity.services.change_password import (
    ChangePasswordService,
    InvalidCurrentPassword,
    InvalidNewPassword,
)
from engipilot_ai.modules.identity.services.logout import (
    InvalidLogoutCSRF,
    LogoutService,
)
from engipilot_ai.modules.identity.services.password_recovery import (
    InvalidPasswordResetData,
    InvalidPasswordResetToken,
    PasswordRecoveryService,
)
from engipilot_ai.modules.identity.services.profile import ProfileService
from engipilot_ai.modules.identity.services.refresh import (
    InvalidRefreshCSRF,
    InvalidRefreshToken,
    RefreshService,
)
from engipilot_ai.modules.identity.services.verification import (
    EmailVerificationService,
    InvalidVerificationToken,
)

shared_router = APIRouter()
password_router = APIRouter()
password_management_router = APIRouter()
registration_router = APIRouter()

DbSession = Annotated[AsyncSession, Depends(get_db_session)]


@registration_router.post(
    "/register",
    dependencies=[Depends(limit_public_auth)],
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer",
)
async def register(
    payload: RegisterRequest,
    session: DbSession,
) -> RegisterResponse:
    try:
        result = await RegistrationService.register(
            session,
            email=payload.email,
            password=payload.password.get_secret_value(),
            first_name=payload.first_name,
            last_name=payload.last_name,
        )

    except EmailAlreadyRegistered as exc:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        ) from exc

    except InvalidRegistrationData as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    return RegisterResponse(
        user_uuid=result.user_uuid,
        email_verification_required=True,
    )


@password_router.post(
    "/resend-verification",
    dependencies=[Depends(limit_public_auth)],
    response_model=ResendVerificationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Resend account verification email",
)
async def resend_verification(
    payload: ResendVerificationRequest,
    session: DbSession,
) -> ResendVerificationResponse:
    await EmailVerificationService.resend_verification(
        session,
        email=str(payload.email),
    )

    return ResendVerificationResponse()


@password_router.post(
    "/verify-email",
    dependencies=[Depends(limit_public_auth)],
    response_model=VerifyEmailResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify customer email address",
)
async def verify_email(
    payload: VerifyEmailRequest,
    session: DbSession,
) -> VerifyEmailResponse:
    try:
        user_uuid = await EmailVerificationService.verify_email(
            session,
            token=payload.token.get_secret_value(),
        )

    except InvalidVerificationToken as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        ) from exc

    return VerifyEmailResponse(
        user_uuid=user_uuid,
        email_verified=True,
    )


@password_router.post(
    "/login",
    dependencies=[Depends(limit_public_auth)],
    response_model=LoginResponse,
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK,
    summary="Sign in with email and password",
    responses={
        401: {"description": "Invalid email or password"},
        403: {"description": "Email verification required"},
    },
)
async def login(
    payload: LoginRequest,
    response: Response,
    session: DbSession,
) -> LoginResponse:
    try:
        result = await LoginService.login(
            session,
            email=payload.email,
            password=payload.password.get_secret_value(),
            client_type="browser",
        )
    except (InvalidCredentials, AccountDisabled) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        ) from exc
    except EmailNotVerified as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required",
        ) from exc

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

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


@shared_router.post(
    "/refresh",
    response_model=RefreshResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate browser refresh token",
    responses={
        401: {"description": "Refresh token invalid, expired, or reused"},
        403: {"description": "CSRF token invalid"},
    },
)
async def refresh(
    request: Request,
    response: Response,
    session: DbSession,
    csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> RefreshResponse:
    refresh_secret = request.cookies.get("cp_refresh")
    if not refresh_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    if not csrf_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token",
        )

    try:
        rotated = await RefreshService.rotate(
            session,
            refresh_secret=refresh_secret,
            csrf_secret=csrf_token,
        )
    except InvalidRefreshCSRF as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token",
        ) from exc
    except InvalidRefreshToken as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        ) from exc

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    settings = get_settings()
    response.set_cookie(
        key="cp_refresh",
        value=rotated.refresh_token,
        max_age=rotated.refresh_cookie_max_age,
        path="/api/v1/auth",
        httponly=True,
        secure=settings.app_env in ("staging", "production"),
        samesite="lax",
    )
    return RefreshResponse(
        user_uuid=rotated.user_uuid,
        session_uuid=rotated.session_uuid,
        access_token=rotated.access_token,
        expires_in=rotated.expires_in,
    )


@shared_router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Log out current browser session",
    responses={403: {"description": "Invalid CSRF token"}},
)
async def logout(
    request: Request,
    response: Response,
    session: DbSession,
    csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> None:
    refresh_secret = request.cookies.get("cp_refresh")

    if refresh_secret:
        if not csrf_token:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid CSRF token",
            )

        try:
            await LogoutService.logout(
                session,
                refresh_secret=refresh_secret,
                csrf_secret=csrf_token,
            )
        except InvalidLogoutCSRF as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid CSRF token",
            ) from exc

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.delete_cookie(
        key="cp_refresh",
        path="/api/v1/auth",
        secure=get_settings().app_env in ("staging", "production"),
        httponly=True,
        samesite="lax",
    )


@password_router.post(
    "/forgot-password",
    dependencies=[Depends(limit_public_auth)],
    response_model=ForgotPasswordResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Request a password reset email",
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    session: DbSession,
) -> ForgotPasswordResponse:
    await PasswordRecoveryService.request_reset(
        session,
        email=str(payload.email),
    )
    return ForgotPasswordResponse()


@password_router.post(
    "/reset-password",
    dependencies=[Depends(limit_public_auth)],
    response_model=ResetPasswordResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset password using a recovery token",
    responses={400: {"description": "Invalid or expired reset token"}},
)
async def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    session: DbSession,
) -> ResetPasswordResponse:
    try:
        await PasswordRecoveryService.reset_password(
            session,
            token=payload.token.get_secret_value(),
            new_password=payload.new_password.get_secret_value(),
        )
    except InvalidPasswordResetToken as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        ) from exc
    except InvalidPasswordResetData as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.delete_cookie(
        key="cp_refresh",
        path="/api/v1/auth",
        secure=get_settings().app_env in ("staging", "production"),
        httponly=True,
        samesite="lax",
    )
    return ResetPasswordResponse()


@shared_router.get(
    "/me",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get own profile",
)
async def get_profile(
    session: DbSession,
    claims: AuthClaims,
    response: Response,
) -> ProfileResponse:
    try:
        user = await AuthenticationService.require_authenticated_user(
            session,
            claims,
        )
    except AuthenticationRejected as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    response.headers["Cache-Control"] = "no-store"
    return ProfileResponse.model_validate(user)


@shared_router.patch(
    "/me",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update own profile",
)
async def update_profile(
    payload: UpdateProfileRequest,
    session: DbSession,
    claims: AuthClaims,
    response: Response,
) -> ProfileResponse:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one profile field is required",
        )
    try:
        user = await ProfileService.update_profile(
            session,
            claims=claims,
            changes=changes,
        )
    except AuthenticationRejected as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    response.headers["Cache-Control"] = "no-store"
    return ProfileResponse.model_validate(user)


@password_management_router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change password and sign out all sessions",
)
async def change_password(
    payload: ChangePasswordRequest,
    session: DbSession,
    claims: AuthClaims,
    response: Response,
) -> None:
    try:
        await ChangePasswordService.change_password(
            session,
            claims=claims,
            current_password=payload.current_password.get_secret_value(),
            new_password=payload.new_password.get_secret_value(),
        )
    except AuthenticationRejected as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InvalidCurrentPassword as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        ) from exc
    except InvalidNewPassword as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.delete_cookie(
        key="cp_refresh",
        path="/api/v1/auth",
        secure=get_settings().app_env in ("staging", "production"),
        httponly=True,
        samesite="lax",
    )


def build_identity_router(features: AuthFeatures) -> APIRouter:
    """Build a fresh route graph from the validated startup settings."""

    router = APIRouter(
        prefix="/auth",
        tags=["Authentication"],
    )

    # Public authentication configuration
    router.include_router(build_capabilities_router(features))

    # Shared authentication endpoints
    router.include_router(shared_router)

    # Google OAuth
    if features.google:
        router.include_router(google_router)

    # Mobile and password
    if features.mobile_password:
        router.include_router(mobile_password_router)

    # Password management
    if features.email_password or features.mobile_password:
        router.include_router(password_management_router)

    # Mobile OTP login
    if features.mobile_otp:
        router.include_router(mobile_otp_router)

    # Email OTP login and registration
    if features.email_otp:
        router.include_router(otp_router)

        if features.public_registration:
            router.include_router(email_signup_router)

    # Mobile OTP registration
    if features.mobile_otp and features.public_registration:
        router.include_router(mobile_signup_router)

    # Email and password
    if features.email_password:
        router.include_router(password_router)

        if features.public_registration:
            router.include_router(registration_router)

    return router
