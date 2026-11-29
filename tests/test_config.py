import pytest
from pydantic import ValidationError
from pytest import MonkeyPatch

from engipilot_ai.core.config import AuthFeatures, Settings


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
        AuthFeatures.model_validate(
            {"email_password": True, "email_magic_link": True}
        )
