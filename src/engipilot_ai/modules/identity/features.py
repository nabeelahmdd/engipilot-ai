"""Authentication feature policy for HTTP and non-HTTP callers."""

from engipilot_ai.core.config import get_settings


class AuthFeatureDisabled(Exception):
    """An authentication operation is disabled by deployment policy."""


def require_email_password() -> None:
    if not get_settings().auth.email_password:
        raise AuthFeatureDisabled("Email/password authentication is disabled")


def require_public_registration() -> None:
    require_email_password()
    if not get_settings().auth.public_registration:
        raise AuthFeatureDisabled("Public registration is disabled")


def require_email_otp() -> None:
    if not get_settings().auth.email_otp:
        raise AuthFeatureDisabled("Email OTP authentication is disabled")


def require_mobile_otp() -> None:
    if not get_settings().auth.mobile_otp:
        raise AuthFeatureDisabled("Mobile OTP authentication is disabled")


def require_mobile_password() -> None:
    if not get_settings().auth.mobile_password:
        raise AuthFeatureDisabled("Mobile/password authentication is disabled")


def require_password_auth() -> None:
    features = get_settings().auth
    if not (features.email_password or features.mobile_password):
        raise AuthFeatureDisabled("Password authentication is disabled")


def require_google() -> None:
    if not get_settings().auth.google:
        raise AuthFeatureDisabled("Google authentication is disabled")
