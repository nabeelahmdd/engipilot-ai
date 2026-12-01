"""Offline OAuth proof and Google OIDC signature validation tests."""

import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from engipilot_ai.modules.identity.social.google import (
    GOOGLE_ISSUER,
    InvalidGoogleIdentity,
    verify_google_identity,
)
from engipilot_ai.modules.identity.social.proof import (
    new_proof,
    pkce_challenge,
    proof_digest,
    proof_matches,
)


def test_pkce_rfc_vector() -> None:
    assert (
        pkce_challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")
        == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
    )


def test_proof_independence_and_redaction() -> None:
    proof = new_proof()
    assert len({proof.state, proof.nonce, proof.verifier}) == 3
    assert proof.state != new_proof().state
    assert proof_matches(proof_digest(proof.nonce), proof.nonce)
    assert not proof_matches(proof_digest(proof.state), proof.nonce)
    assert proof.state not in repr(proof)
    assert proof.nonce not in repr(proof)
    assert proof.verifier not in repr(proof)


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"aud": "wrong-client"},
        {"iss": "https://attacker.example"},
        {"nonce": "wrong-nonce"},
        {"email_verified": False},
        {"email_verified": "true"},
        {"sub": ""},
        {"azp": "wrong-client"},
        {"aud": ["client", "other"]},
        {"exp": 1},
        {"iat": 9999999999},
    ],
)
def test_google_signed_claims(change: dict[str, object]) -> None:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(private.public_key()))
    jwk["kid"] = "test-key"
    now = datetime.now(UTC)
    claims: dict[str, object] = {
        "iss": GOOGLE_ISSUER,
        "sub": "provider-subject",
        "aud": "client",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "nonce": "expected-nonce",
        "email": "person@example.com",
        "email_verified": True,
    }
    claims.update(change)
    token = jwt.encode(claims, private, algorithm="RS256", headers={"kid": "test-key"})
    if change:
        with pytest.raises(InvalidGoogleIdentity):
            verify_google_identity(
                token,
                keys=[jwk],
                client_id="client",
                nonce_digest=proof_digest("expected-nonce"),
            )
    else:
        identity = verify_google_identity(
            token,
            keys=[jwk],
            client_id="client",
            nonce_digest=proof_digest("expected-nonce"),
        )
        assert identity.subject == "provider-subject"


def test_google_rejects_untrusted_signature() -> None:
    trusted = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key = json.loads(RSAAlgorithm.to_jwk(trusted.public_key()))
    key["kid"] = "test-key"
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "iss": GOOGLE_ISSUER,
            "sub": "provider-subject",
            "aud": "client",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
            "nonce": "expected-nonce",
            "email": "person@example.com",
            "email_verified": True,
        },
        attacker,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )
    with pytest.raises(InvalidGoogleIdentity):
        verify_google_identity(
            token,
            keys=[key],
            client_id="client",
            nonce_digest=proof_digest("expected-nonce"),
        )
