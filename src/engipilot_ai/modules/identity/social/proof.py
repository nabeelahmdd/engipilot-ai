"""OAuth browser proof primitives shared by social providers."""

import base64
import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class OAuthProof:
    state: str = field(repr=False)
    nonce: str = field(repr=False)
    verifier: str = field(repr=False)


def new_proof() -> OAuthProof:
    """Generate independent, cryptographically random browser proof values."""
    return OAuthProof(
        state=secrets.token_urlsafe(32),
        nonce=secrets.token_urlsafe(32),
        verifier=secrets.token_urlsafe(48),
    )


def pkce_challenge(verifier: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._~-]{43,128}", verifier):
        raise ValueError("Invalid PKCE verifier")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def proof_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def proof_matches(expected_digest: str, candidate: str) -> bool:
    return bool(candidate) and hmac.compare_digest(
        expected_digest, proof_digest(candidate)
    )
