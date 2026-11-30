"""Create and consume browser-bound OAuth proof transactions."""

import secrets
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Literal

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.modules.identity.models.social import OAuthTransaction
from engipilot_ai.modules.identity.social.proof import (
    OAuthProof,
    new_proof,
    proof_digest,
    proof_matches,
)
from engipilot_ai.modules.identity.tokens import utcnow

Provider = Literal["google", "apple", "github"]
OAUTH_TTL_SECONDS = 600


class InvalidOAuthTransaction(Exception):
    """Expired, replayed or incorrectly bound authorization request."""


@dataclass(frozen=True, slots=True)
class StartedOAuth:
    proof: OAuthProof = field(repr=False)
    browser_secret: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class ConsumedOAuth:
    verifier: str = field(repr=False)
    nonce_digest: str = field(repr=False)


async def start_transaction(
    session: AsyncSession,
    *,
    provider: Provider,
    cipher: Fernet,
    binding: str = "login",
) -> StartedOAuth:
    proof = new_proof()
    browser_secret = secrets.token_urlsafe(32)
    async with session.begin():
        session.add(
            OAuthTransaction(
                provider=provider,
                state_digest=proof_digest(proof.state),
                browser_digest=proof_digest(browser_secret),
                nonce_digest=proof_digest(proof.nonce),
                encrypted_verifier=cipher.encrypt(
                    f"{proof.verifier}:{binding}".encode("ascii")
                ),
                expires_at=utcnow() + timedelta(seconds=OAUTH_TTL_SECONDS),
            )
        )
    return StartedOAuth(proof=proof, browser_secret=browser_secret)


async def consume_transaction(
    session: AsyncSession,
    *,
    provider: Provider,
    state: str,
    browser_secret: str,
    cipher: Fernet,
    binding: str = "login",
) -> ConsumedOAuth:
    if not 1 <= len(state) <= 128 or not 1 <= len(browser_secret) <= 128:
        raise InvalidOAuthTransaction()
    async with session.begin():
        record = await session.scalar(
            select(OAuthTransaction)
            .where(
                OAuthTransaction.state_digest == proof_digest(state),
                OAuthTransaction.provider == provider,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        now = utcnow()
        if (
            record is None
            or record.expires_at <= now
            or record.consumed_at is not None
            or record.encrypted_verifier is None
            or not proof_matches(record.browser_digest, browser_secret)
        ):
            raise InvalidOAuthTransaction()
        try:
            payload = cipher.decrypt(record.encrypted_verifier).decode("ascii")
            verifier, stored_binding = payload.split(":", 1)
            if stored_binding != binding:
                raise InvalidOAuthTransaction()
        except (InvalidToken, UnicodeError, ValueError) as exc:
            raise InvalidOAuthTransaction() from exc
        result = ConsumedOAuth(verifier=verifier, nonce_digest=record.nonce_digest)
        record.consumed_at = now
        record.encrypted_verifier = None
    # Commit before exchanging the code; an external failure cannot reopen state.
    return result
