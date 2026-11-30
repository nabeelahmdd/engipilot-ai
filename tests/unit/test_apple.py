"""Offline Apple client secret and signed identity tests."""

import json
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from jwt.algorithms import RSAAlgorithm

from engipilot_ai.modules.identity.social.apple import (
    APPLE_ISSUER,
    InvalidAppleIdentity,
    authorization_url,
    client_secret,
    verify_apple_identity,
)
from engipilot_ai.modules.identity.social.proof import new_proof, proof_digest


def test_client_secret() -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    token = client_secret(team_id="team", client_id="service", key_id="kid", key=key)
    claims = jwt.decode(
        token, key.public_key(), algorithms=["ES256"], audience=APPLE_ISSUER
    )
    assert claims["iss"] == "team"
    assert claims["sub"] == "service"
    assert claims["exp"] - claims["iat"] == 300
    assert jwt.get_unverified_header(token)["kid"] == "kid"


def test_authorization_contract() -> None:
    proof = new_proof()
    url = urlsplit(
        authorization_url(
            client_id="service",
            redirect_uri="https://example.com/callback",
            proof=proof,
        )
    )
    query = parse_qs(url.query)
    assert url.netloc == "appleid.apple.com"
    assert query["response_mode"] == ["form_post"]
    assert query["state"] == [proof.state]
    assert query["nonce"] == [proof.nonce]


def test_signed_identity() -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk["kid"] = "apple-key"
    now = int(datetime.now(UTC).timestamp())
    claims = {
        "iss": APPLE_ISSUER,
        "aud": "service",
        "sub": "stable-subject",
        "iat": now,
        "exp": now + 300,
        "nonce": "nonce",
        "email": "relay@example.com",
        "email_verified": "true",
    }
    token = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "apple-key"})
    identity = verify_apple_identity(
        token, keys=[jwk], client_id="service", nonce_digest=proof_digest("nonce")
    )
    assert identity.subject == "stable-subject"
    assert identity.email == "relay@example.com"
    with pytest.raises(InvalidAppleIdentity):
        verify_apple_identity(
            token, keys=[jwk], client_id="service", nonce_digest=proof_digest("wrong")
        )
    with pytest.raises(InvalidAppleIdentity):
        verify_apple_identity(
            token, keys=[jwk], client_id="wrong", nonce_digest=proof_digest("nonce")
        )
    with pytest.raises(InvalidAppleIdentity):
        verify_apple_identity(
            token, keys=[], client_id="service", nonce_digest=proof_digest("nonce")
        )
