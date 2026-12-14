"""Public authentication capability discovery."""

from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel

from engipilot_ai.core.config import AuthFeatures

AuthMethod = Literal[
    "email_password",
    "email_otp",
    "mobile_password",
    "mobile_otp",
    "google",
]


class AuthCapabilitiesResponse(BaseModel):
    """Authentication methods available to the frontend."""

    login_methods: list[AuthMethod]
    registration_methods: list[AuthMethod]

    public_registration: bool
    password_reset: bool
    password_change: bool


def build_capabilities_router(
    features: AuthFeatures,
) -> APIRouter:
    """Build public authentication discovery routes."""

    router = APIRouter()

    @router.get(
        "/capabilities",
        response_model=AuthCapabilitiesResponse,
        summary="Discover available authentication methods",
    )
    async def get_capabilities(
        response: Response,
    ) -> AuthCapabilitiesResponse:
        response.headers["Cache-Control"] = "no-store"

        login_methods: list[AuthMethod] = []
        registration_methods: list[AuthMethod] = []

        if features.email_password:
            login_methods.append("email_password")

        if features.email_otp:
            login_methods.append("email_otp")

        if features.mobile_password:
            login_methods.append("mobile_password")

        if features.mobile_otp:
            login_methods.append("mobile_otp")

        if features.google:
            login_methods.append("google")

        if features.public_registration:
            if features.email_password:
                registration_methods.append("email_password")

            if features.email_otp:
                registration_methods.append("email_otp")

            if features.mobile_otp:
                registration_methods.append("mobile_otp")

        return AuthCapabilitiesResponse(
            login_methods=login_methods,
            registration_methods=registration_methods,
            public_registration=features.public_registration,
            password_reset=features.email_password,
            password_change=(features.email_password or features.mobile_password),
        )

    return router
