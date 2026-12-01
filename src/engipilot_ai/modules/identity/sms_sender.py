"""Provider boundary for SMS, with a Twilio HTTPS implementation."""

import asyncio
import base64
import http.client
from typing import Protocol
from urllib.parse import urlencode

from engipilot_ai.core.config import get_settings


class SMSSender(Protocol):
    async def send(self, *, recipient: str, code: str) -> None: ...


def send_twilio(recipient: str, code: str) -> None:
    settings = get_settings()
    if settings.app_env == "test":
        raise RuntimeError("Real SMS disabled in test")
    settings.validate_mobile_otp_runtime()
    sid = settings.twilio_account_sid
    token = settings.twilio_auth_token
    assert sid is not None and token is not None
    authorization = base64.b64encode(
        f"{sid}:{token.get_secret_value()}".encode("ascii")
    ).decode("ascii")
    payload = urlencode(
        {
            "To": recipient,
            "MessagingServiceSid": settings.twilio_messaging_service_sid,
            "Body": f"CommercePilot sign-in code: {code}. Never share it.",
            "ValidityPeriod": "60",
        }
    )
    connection = http.client.HTTPSConnection("api.twilio.com", timeout=10)
    try:
        connection.request(
            "POST",
            f"/2010-04-01/Accounts/{sid}/Messages.json",
            body=payload,
            headers={
                "Authorization": f"Basic {authorization}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise RuntimeError("SMS provider rejected request")
    finally:
        connection.close()


class TwilioSMSSender:
    async def send(self, *, recipient: str, code: str) -> None:
        await asyncio.to_thread(send_twilio, recipient, code)
