"""Fixed-origin Apple authorization code exchange and trusted JWKS retrieval."""

import asyncio

from cryptography.hazmat.primitives.asymmetric import ec

from engipilot_ai.modules.identity.social.apple import (
    AppleIdentity,
    InvalidAppleIdentity,
    client_secret,
    verify_apple_identity,
)
from engipilot_ai.modules.identity.social.google import InvalidGoogleIdentity
from engipilot_ai.modules.identity.social.google_transport import request_json


def exchange_apple_code_sync(
    *,
    code: str,
    nonce_digest: str,
    client_id: str,
    team_id: str,
    key_id: str,
    key: ec.EllipticCurvePrivateKey,
    redirect_uri: str,
) -> AppleIdentity:
    if not 1 <= len(code) <= 4096:
        raise InvalidAppleIdentity()
    try:
        tokens = request_json(
            "appleid.apple.com",
            "/auth/token",
            form={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret(
                    team_id=team_id, client_id=client_id, key_id=key_id, key=key
                ),
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        token = tokens.get("id_token")
        if not isinstance(token, str):
            raise InvalidAppleIdentity()
        jwks = request_json("appleid.apple.com", "/auth/keys")
        keys = jwks.get("keys")
        if not isinstance(keys, list) or not all(isinstance(k, dict) for k in keys):
            raise InvalidAppleIdentity()
        return verify_apple_identity(
            token, keys=keys, client_id=client_id, nonce_digest=nonce_digest
        )
    except (InvalidGoogleIdentity, ValueError) as exc:
        raise InvalidAppleIdentity() from exc


async def exchange_apple_code(
    *,
    code: str,
    nonce_digest: str,
    client_id: str,
    team_id: str,
    key_id: str,
    key: ec.EllipticCurvePrivateKey,
    redirect_uri: str,
) -> AppleIdentity:
    return await asyncio.to_thread(
        exchange_apple_code_sync,
        code=code,
        nonce_digest=nonce_digest,
        client_id=client_id,
        team_id=team_id,
        key_id=key_id,
        key=key,
        redirect_uri=redirect_uri,
    )
