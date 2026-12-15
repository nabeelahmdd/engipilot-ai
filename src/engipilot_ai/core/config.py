"""Centralized environment configuration validated using Pydantic Settings."""

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: engipilot-ai/
BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / ".env"
SECRETS_DIR = BASE_DIR / ".secrets"


class AuthFeatures(BaseModel):
    """Supported authentication methods, configured at application startup."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    email_password: bool = True
    email_otp: bool = False

    mobile_password: bool = False
    mobile_otp: bool = False

    google: bool = False
    apple: bool = False
    github: bool = False

    public_registration: bool = True

    @model_validator(mode="after")
    def require_login_method(self) -> "AuthFeatures":
        if not any(
            (
                self.email_password,
                self.email_otp,
                self.mobile_password,
                self.mobile_otp,
                self.google,
                self.apple,
                self.github,
            )
        ):
            raise ValueError("At least one authentication method must be enabled")

        return self

    def validate_runtime_support(self) -> None:
        """Fail startup when an enabled provider has no implementation."""

        unsupported = [
            name
            for name, enabled in (
                ("apple", self.apple),
                ("github", self.github),
            )
            if enabled
        ]

        if unsupported:
            raise ValueError(
                "Authentication methods are not implemented: " + ", ".join(unsupported)
            )

        if not (
            self.email_password
            or self.email_otp
            or self.mobile_password
            or self.mobile_otp
            or self.google
        ):
            raise ValueError("No implemented authentication method is enabled")


class Settings(BaseSettings):
    """Centralized application settings."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )

    # Application configuration
    app_env: Literal["local", "test", "staging", "production"] = "local"

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Database configuration
    database_url: str = Field(min_length=1)

    # Authentication feature configuration
    auth: AuthFeatures = Field(default_factory=AuthFeatures)

    # JWT configuration
    jwt_private_key_file: Path = SECRETS_DIR / "jwt-private.pem"
    jwt_public_key_file: Path = SECRETS_DIR / "jwt-public.pem"

    jwt_issuer: str = "engipilot-local"
    jwt_audience: str = "engipilot-api"
    jwt_key_id: str = "local-v1"

    jwt_access_minutes: int = Field(
        default=5,
        ge=1,
        le=15,
    )

    refresh_session_days: int = Field(
        default=14,
        ge=1,
        le=30,
    )

    # Email verification and password reset
    email_verification_hours: int = Field(
        default=24,
        ge=1,
        le=72,
    )

    password_reset_minutes: int = Field(
        default=30,
        ge=5,
        le=60,
    )

    # Email encryption and OTP configuration
    email_outbox_key: SecretStr | None = None
    email_otp_hmac_key: SecretStr | None = None

    # Google OAuth configuration
    oauth_state_key: SecretStr | None = None
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    google_redirect_uri: str | None = None

    # Mobile OTP configuration
    mobile_otp_hmac_key: SecretStr | None = None
    sms_outbox_key: SecretStr | None = None

    # Twilio configuration
    twilio_account_sid: str | None = None
    twilio_auth_token: SecretStr | None = None
    twilio_messaging_service_sid: str | None = None

    # Authentication rate limiting
    auth_rate_limit_max_requests: int = Field(
        default=12,
        ge=1,
        le=1000,
    )

    auth_rate_limit_window_seconds: int = Field(
        default=60,
        ge=1,
        le=3600,
    )

    # SMTP configuration
    smtp_host: str = "127.0.0.1"

    smtp_port: int = Field(
        default=1025,
        ge=1,
        le=65535,
    )

    smtp_from_address: str = "no-reply@commercepilot.local"
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_use_starttls: bool = False
    smtp_use_ssl: bool = False

    email_worker_poll_seconds: float = Field(
        default=2.0,
        ge=0.2,
        le=60,
    )

    @field_validator(
        "jwt_private_key_file",
        "jwt_public_key_file",
        mode="after",
    )
    @classmethod
    def resolve_key_path(cls, value: Path) -> Path:
        """Resolve relative JWT key paths against the project root."""

        value = value.expanduser()

        if not value.is_absolute():
            value = BASE_DIR / value

        return value.resolve()

    def validate_auth_runtime(self) -> None:
        self.auth.validate_runtime_support()

        if self.auth.email_password or self.auth.email_otp:
            self.validate_email_outbox_runtime()

        if self.auth.google:
            self.validate_google_runtime()

        if self.auth.mobile_otp:
            self.validate_mobile_otp_runtime()

        if not self.auth.email_otp:
            return

        key = self.email_otp_hmac_key

        if key is None:
            raise ValueError("EMAIL_OTP_HMAC_KEY is required for email OTP")

        if not re.fullmatch(
            r"[0-9a-fA-F]{64}",
            key.get_secret_value(),
        ):
            raise ValueError("EMAIL_OTP_HMAC_KEY must contain 64 hex characters")

    def validate_mobile_otp_runtime(self) -> None:
        """Validate mobile OTP and Twilio configuration."""

        key = self.mobile_otp_hmac_key

        if key is None or not re.fullmatch(
            r"[0-9a-fA-F]{64}",
            key.get_secret_value(),
        ):
            raise ValueError("MOBILE_OTP_HMAC_KEY must contain 64 hex characters")

        if self.sms_outbox_key is None:
            raise ValueError("SMS_OUTBOX_KEY is required for mobile OTP")

        try:
            Fernet(self.sms_outbox_key.get_secret_value().encode("ascii"))
        except (ValueError, UnicodeEncodeError) as exc:
            raise ValueError("Invalid SMS_OUTBOX_KEY") from exc

        if self.app_env == "test":
            return

        if (
            not re.fullmatch(
                r"AC[0-9a-fA-F]{32}",
                self.twilio_account_sid or "",
            )
            or not re.fullmatch(
                r"MG[0-9a-fA-F]{32}",
                self.twilio_messaging_service_sid or "",
            )
            or self.twilio_auth_token is None
            or not self.twilio_auth_token.get_secret_value()
        ):
            raise ValueError(
                "Twilio SMS credentials and messaging service are required"
            )

    def validate_google_runtime(self) -> None:
        """Validate Google OAuth configuration."""

        if not self.google_client_id or not self.google_client_secret:
            raise ValueError("Google client credentials are required")

        if not self.google_client_secret.get_secret_value():
            raise ValueError("Google client secret is required")

        if self.oauth_state_key is None:
            raise ValueError("OAUTH_STATE_KEY is required")

        try:
            Fernet(self.oauth_state_key.get_secret_value().encode("ascii"))
        except (ValueError, UnicodeEncodeError) as exc:
            raise ValueError("Invalid OAUTH_STATE_KEY") from exc

        redirect = urlsplit(self.google_redirect_uri or "")

        if (
            not redirect.hostname
            or redirect.username is not None
            or redirect.password is not None
            or redirect.fragment
            or redirect.query
            or not redirect.path
            or (
                redirect.scheme != "https"
                and not (
                    self.app_env in ("local", "test")
                    and redirect.scheme == "http"
                    and redirect.hostname
                    in (
                        "localhost",
                        "127.0.0.1",
                        "::1",
                    )
                )
            )
        ):
            raise ValueError("Google redirect URI must be an exact trusted URL")

    def validate_email_outbox_runtime(self) -> None:
        """Validate email outbox encryption configuration."""

        if self.email_outbox_key is None:
            raise ValueError("EMAIL_OUTBOX_KEY is required")

        try:
            Fernet(self.email_outbox_key.get_secret_value().encode("ascii"))
        except (ValueError, UnicodeEncodeError) as exc:
            raise ValueError("Invalid EMAIL_OUTBOX_KEY") from exc


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""

    if os.environ.get("APP_ENV") == "test":
        return Settings(_env_file=None)

    return Settings()
