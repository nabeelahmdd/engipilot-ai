"""SMTP delivery adapter for identity emails."""

import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from engipilot_ai.core.config import get_settings


def _send_smtp_message(
    message: EmailMessage,
    *,
    host: str,
    port: int,
    username: str | None,
    password: str | None,
    use_starttls: bool,
    use_ssl: bool,
) -> None:
    """Send using blocking stdlib SMTP with a bounded network timeout."""
    context = ssl.create_default_context()
    client: smtplib.SMTP

    if use_ssl:
        client = smtplib.SMTP_SSL(
            host=host,
            port=port,
            timeout=10,
            context=context,
        )
    else:
        client = smtplib.SMTP(host=host, port=port, timeout=10)

    with client as smtp:
        if use_starttls:
            smtp.starttls(context=context)

        if username is not None:
            if password is None:
                raise RuntimeError("SMTP_PASSWORD must be configured")
            smtp.login(username, password)

        smtp.send_message(message)


class SMTPEmailSender:
    """Async-compatible adapter for local Mailpit or a configured SMTP provider."""

    async def send(
        self,
        *,
        recipient: str,
        subject: str,
        body: str,
    ) -> None:
        settings = get_settings()

        if settings.smtp_use_starttls and settings.smtp_use_ssl:
            raise ValueError("SMTP SSL and STARTTLS cannot both be enabled")

        secure_transport = settings.smtp_use_ssl or settings.smtp_use_starttls

        if settings.app_env in ("staging", "production") and not secure_transport:
            raise RuntimeError("Encrypted SMTP is required outside local/test")

        if settings.smtp_username and not secure_transport:
            raise RuntimeError("SMTP authentication requires TLS")

        if settings.smtp_username and settings.smtp_password is None:
            raise RuntimeError("SMTP_PASSWORD must be configured")

        message = EmailMessage()
        message["From"] = settings.smtp_from_address
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)

        await asyncio.to_thread(
            _send_smtp_message,
            message,
            host=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username,
            password=(
                settings.smtp_password.get_secret_value()
                if settings.smtp_password is not None
                else None
            ),
            use_starttls=settings.smtp_use_starttls,
            use_ssl=settings.smtp_use_ssl,
        )


# Compatibility with earlier development imports.
LocalSMTPEmailSender = SMTPEmailSender
