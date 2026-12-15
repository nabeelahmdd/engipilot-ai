from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr, ValidationError
from pytest import MonkeyPatch

from engipilot_ai.core.config import AuthFeatures, Settings, get_settings


def test_settings_from_environment(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5434/db")
    monkeypatch.setenv("APP_ENV", "test")
    settings = Settings(_env_file=None)
    assert settings.app_env == "test"
    assert settings.database_url.endswith("/db")


def test_reject_invalid_environment(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="not-real",
            database_url="postgresql+asyncpg://u:p@localhost/db",
        )


def test_default_auth_methods_preserve_current_email_login() -> None:
    features = AuthFeatures()
    assert features.email_password is True
    assert features.email_otp is False
    assert features.mobile_password is False
    assert features.mobile_otp is False
    assert features.google is False
    assert features.apple is False
    assert features.github is False
    assert features.public_registration is True


def test_auth_methods_from_nested_environment(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/db")
    monkeypatch.setenv("AUTH__EMAIL_PASSWORD", "false")
    monkeypatch.setenv("AUTH__EMAIL_OTP", "true")
    monkeypatch.setenv("AUTH__MOBILE_OTP", "true")
    monkeypatch.setenv("AUTH__GOOGLE", "true")
    monkeypatch.setenv("AUTH__PUBLIC_REGISTRATION", "false")

    settings = Settings(_env_file=None)
    assert settings.auth.email_password is False
    assert settings.auth.email_otp is True
    assert settings.auth.mobile_otp is True
    assert settings.auth.google is True
    assert settings.auth.public_registration is False


def test_reject_no_login_method_enabled() -> None:
    with pytest.raises(ValidationError, match="At least one authentication method"):
        AuthFeatures(
            email_password=False,
            email_otp=False,
            mobile_password=False,
            mobile_otp=False,
            google=False,
            apple=False,
            github=False,
        )


def test_reject_unknown_auth_feature() -> None:
    with pytest.raises(ValidationError):
        AuthFeatures.model_validate({"email_password": True, "email_magic_link": True})


def test_test_settings_ignore_development_dotenv(
    monkeypatch: MonkeyPatch, tmp_path: Path
) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("SMTP_HOST=development.invalid\n", encoding="utf-8")
    monkeypatch.setitem(Settings.model_config, "env_file", dotenv)
    monkeypatch.delenv("SMTP_HOST", raising=False)
    get_settings.cache_clear()

    assert get_settings().app_env == "test"
    assert get_settings().smtp_host == "127.0.0.1"
    assert get_settings().auth.email_password is True


@pytest.mark.parametrize("key", [None, "invalid"])
def test_email_password_requires_valid_outbox_key(key: str | None) -> None:
    settings = Settings(
        _env_file=None,
        auth=AuthFeatures(),
        email_outbox_key=SecretStr(key) if key is not None else None,
    )

    with pytest.raises(ValueError, match="EMAIL_OUTBOX_KEY"):
        settings.validate_auth_runtime()


def test_mobile_password_does_not_require_email_outbox_key() -> None:
    settings = Settings(
        _env_file=None,
        auth=AuthFeatures(email_password=False, mobile_password=True),
        email_outbox_key=None,
    )

    settings.validate_auth_runtime()


def test_email_otp_requires_outbox_key() -> None:
    settings = Settings(
        _env_file=None,
        auth=AuthFeatures(email_password=False, email_otp=True),
        email_otp_hmac_key=SecretStr("ab" * 32),
        email_outbox_key=None,
    )

    with pytest.raises(ValueError, match="EMAIL_OUTBOX_KEY"):
        settings.validate_auth_runtime()


def test_email_password_accepts_valid_outbox_key() -> None:
    settings = Settings(
        _env_file=None,
        auth=AuthFeatures(),
        email_outbox_key=SecretStr(Fernet.generate_key().decode("ascii")),
    )

    settings.validate_auth_runtime()
