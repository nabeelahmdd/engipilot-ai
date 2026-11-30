"""Shared OTP policy and cryptographic primitives."""

import hmac
import secrets
from datetime import timedelta
from uuid import UUID

OTP_TTL = timedelta(minutes=5)
OTP_COOLDOWN = timedelta(seconds=60)
OTP_WINDOW = timedelta(hours=1)
OTP_MAX_SENDS = 3
OTP_MAX_ATTEMPTS = 5


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def otp_mac(
    key: str, channel: str, challenge_id: UUID, identifier: str, version: int, code: str
) -> str:
    message = f"{channel}-login-v1:{challenge_id}:{version}:{identifier}:{code}"
    return hmac.digest(
        bytes.fromhex(key), message.encode("utf-8"), "sha256"
    ).hex()
