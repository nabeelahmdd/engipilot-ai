"""Signed JWT negative and boundary tests with ephemeral RSA keys."""

import uuid
from datetime import UTC, datetime
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.tokens import (
    InvalidAccessToken,
    issue_access_token,
    validate_access_token,
)


@pytest.fixture(scope="module")
def rsa_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.mark.parametrize(
    "mutation",
    [
        "valid",
        "wrong_signature",
        "wrong_kid",
        "wrong_issuer",
        "wrong_audience",
        "missing_subject",
        "missing_session",
        "missing_version",
        "expired",
        "future_nbf",
        "future_iat",
        "inverted_lifetime",
        "excess_lifetime",
        "string_expiry",
        "bool_version",
        "zero_version",
        "wrong_type",
        "invalid_uuid",
        "numeric_session",
        "hs256",
        "unsigned",
    ],
)
def test_signed_access_claims(rsa_key: rsa.RSAPrivateKey, mutation: str) -> None:
    settings = get_settings()
    now = int(datetime.now(UTC).timestamp())
    user_id, session_id, token_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    claims: dict[str, object] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": str(token_id),
        "auth_version": 1,
        "token_type": "access",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "nbf": now,
        "exp": now + settings.jwt_access_minutes * 60,
    }
    updates: dict[str, dict[str, object]] = {
        "wrong_issuer": {"iss": "untrusted"},
        "wrong_audience": {"aud": "other-api"},
        "expired": {"iat": now - 120, "nbf": now - 120, "exp": now - 30},
        "future_nbf": {"nbf": now + 60},
        "future_iat": {"iat": now + 60},
        "inverted_lifetime": {"iat": now, "exp": now},
        "excess_lifetime": {"exp": now + settings.jwt_access_minutes * 60 + 1},
        "string_expiry": {"exp": str(now + 30)},
        "bool_version": {"auth_version": True},
        "zero_version": {"auth_version": 0},
        "wrong_type": {"token_type": "refresh"},
        "invalid_uuid": {"sid": "not-a-uuid"},
        "numeric_session": {"sid": 123},
    }
    claims.update(updates.get(mutation, {}))
    if mutation in {"missing_subject", "missing_session", "missing_version"}:
        claims.pop(
            {
                "missing_subject": "sub",
                "missing_session": "sid",
                "missing_version": "auth_version",
            }[mutation]
        )
    header = {"kid": "wrong" if mutation == "wrong_kid" else settings.jwt_key_id}
    if mutation == "hs256":
        token = jwt.encode(claims, "x" * 32, algorithm="HS256", headers=header)
    elif mutation == "unsigned":
        token = jwt.encode(claims, "", algorithm="none", headers=header)
    else:
        key = (
            rsa.generate_private_key(public_exponent=65537, key_size=2048)
            if mutation == "wrong_signature"
            else rsa_key
        )
        token = jwt.encode(claims, key, algorithm="RS256", headers=header)
    with patch(
        "engipilot_ai.modules.identity.tokens.verification_key",
        return_value=rsa_key.public_key(),
    ):
        if mutation == "valid":
            result = validate_access_token(token)
            assert result.user_uuid == user_id
            assert result.session_uuid == session_id
            assert result.token_uuid == token_id
            assert result.auth_version == 1
        else:
            with pytest.raises(InvalidAccessToken):
                validate_access_token(token)


@pytest.mark.parametrize("token", ["", "x" * 8193, "not-a-jwt"])
def test_malformed_access_tokens(rsa_key: rsa.RSAPrivateKey, token: str) -> None:
    with (
        patch(
            "engipilot_ai.modules.identity.tokens.verification_key",
            return_value=rsa_key.public_key(),
        ),
        pytest.raises(InvalidAccessToken),
    ):
        validate_access_token(token)


@pytest.mark.parametrize("version", [0, -1, True])
def test_issuer_rejects_invalid_version(version: int) -> None:
    with pytest.raises(ValueError, match="Invalid authentication version"):
        issue_access_token(uuid.uuid4(), uuid.uuid4(), version)
