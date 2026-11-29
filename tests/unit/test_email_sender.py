"""SMTP settings and adapter behavior without external network calls."""

import asyncio
from email.message import EmailMessage
from typing import Any

import pytest

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity import email_sender


def test_mailpit_sender_uses_configured_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    def fake_send(
        message: EmailMessage,
        **kwargs: Any,
    ) -> None:
        captured["message"] = message
        captured.update(kwargs)

    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SMTP_PORT", "1025")
    monkeypatch.delenv("SMTP_USERNAME", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    monkeypatch.setenv("SMTP_USE_STARTTLS", "false")
    monkeypatch.setenv("SMTP_USE_SSL", "false")
    monkeypatch.setattr(email_sender, "_send_smtp_message", fake_send)
    get_settings.cache_clear()
    try:
        asyncio.run(
            email_sender.SMTPEmailSender().send(
                recipient="customer@example.com",
                subject="Verify email",
                body="Test token",
            )
        )
        assert captured["host"] == "127.0.0.1"
        assert captured["port"] == 1025
        assert captured["username"] is None
        assert captured["use_starttls"] is False
        assert captured["use_ssl"] is False
        assert captured["message"]["To"] == "customer@example.com"
        assert "Test token" in captured["message"].get_content()
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    ("environment", "username", "starttls", "ssl_enabled"),
    [
        ("production", None, "false", "false"),
        ("local", "smtp-user", "false", "false"),
        ("local", None, "true", "true"),
    ],
)
def test_unsafe_smtp_config_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
    username: str | None,
    starttls: str,
    ssl_enabled: str,
) -> None:
    monkeypatch.setenv("APP_ENV", environment)
    monkeypatch.setenv("SMTP_USE_STARTTLS", starttls)
    monkeypatch.setenv("SMTP_USE_SSL", ssl_enabled)
    if username is None:
        monkeypatch.delenv("SMTP_USERNAME", raising=False)
    else:
        monkeypatch.setenv("SMTP_USERNAME", username)
    get_settings.cache_clear()
    try:
        with pytest.raises((RuntimeError, ValueError)):
            asyncio.run(
                email_sender.SMTPEmailSender().send(
                    recipient="customer@example.com",
                    subject="Verify",
                    body="Token",
                )
            )
    finally:
        get_settings.cache_clear()
