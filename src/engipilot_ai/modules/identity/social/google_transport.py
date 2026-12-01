"""Fixed-origin Google code exchange; never persist provider access tokens."""

import asyncio
import http.client
import json
from urllib.parse import urlencode

from engipilot_ai.modules.identity.social.google import (
    GoogleIdentity,
    InvalidGoogleIdentity,
    verify_google_identity,
)
from engipilot_ai.modules.identity.social.proof import OAuthProof, pkce_challenge

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
MAX_RESPONSE_BYTES = 256 * 1024


def authorization_url(*, client_id: str, redirect_uri: str, proof: OAuthProof) -> str:
    return (
        GOOGLE_AUTH_URL
        + "?"
        + urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": "openid email",
                "state": proof.state,
                "nonce": proof.nonce,
                "code_challenge": pkce_challenge(proof.verifier),
                "code_challenge_method": "S256",
            }
        )
    )


def request_json(
    host: str, path: str, *, form: dict[str, str] | None = None
) -> dict[str, object]:
    """Bound response size; no redirects, caller-controlled URLs or body logging."""
    conn = http.client.HTTPSConnection(host, timeout=10)
    try:
        if form is None:
            conn.request("GET", path, headers={"Accept": "application/json"})
        else:
            conn.request(
                "POST",
                path,
                body=urlencode(form),
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                },
            )
        response = conn.getresponse()
        if response.status != 200:
            raise InvalidGoogleIdentity()
        payload = response.read(MAX_RESPONSE_BYTES + 1)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise InvalidGoogleIdentity()
        data = json.loads(payload)
        if not isinstance(data, dict):
            raise InvalidGoogleIdentity()
        return data
    except (OSError, http.client.HTTPException, ValueError) as exc:
        raise InvalidGoogleIdentity() from exc
    finally:
        conn.close()


def exchange_google_code_sync(
    *,
    code: str,
    verifier: str,
    nonce_digest: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
) -> GoogleIdentity:
    if not 1 <= len(code) <= 4096:
        raise InvalidGoogleIdentity()
    tokens = request_json(
        "oauth2.googleapis.com",
        "/token",
        form={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        },
    )
    token = tokens.get("id_token")
    if not isinstance(token, str):
        raise InvalidGoogleIdentity()
    jwks = request_json("www.googleapis.com", "/oauth2/v3/certs")
    keys = jwks.get("keys")
    if not isinstance(keys, list) or not all(isinstance(key, dict) for key in keys):
        raise InvalidGoogleIdentity()
    return verify_google_identity(
        token, keys=keys, client_id=client_id, nonce_digest=nonce_digest
    )


async def exchange_google_code(
    *,
    code: str,
    verifier: str,
    nonce_digest: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
) -> GoogleIdentity:
    return await asyncio.to_thread(
        exchange_google_code_sync,
        code=code,
        verifier=verifier,
        nonce_digest=nonce_digest,
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
    )
