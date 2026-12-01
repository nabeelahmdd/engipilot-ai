"""Apple OIDC proof verification and short-lived ES256 client credentials."""

from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlencode

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from jwt import InvalidTokenError, PyJWK

from engipilot_ai.modules.identity.social.proof import OAuthProof, proof_matches

APPLE_ISSUER = "https://appleid.apple.com"


class InvalidAppleIdentity(Exception):
    """Apple authentication proof is invalid."""


@dataclass(frozen=True, slots=True)
class AppleIdentity:
    subject: str
    email: str | None


def client_secret(
    *, team_id: str, client_id: str, key_id: str, key: ec.EllipticCurvePrivateKey
) -> str:
    if not team_id or not client_id or not key_id:
        raise ValueError("Missing Apple client configuration")
    if not isinstance(key.curve, ec.SECP256R1):
        raise ValueError("Apple requires a P-256 signing key")
    now = int(datetime.now(UTC).timestamp())
    return jwt.encode(
        {
            "iss": team_id,
            "sub": client_id,
            "aud": APPLE_ISSUER,
            "iat": now,
            "exp": now + 300,
        },
        key,
        algorithm="ES256",
        headers={"kid": key_id},
    )


def authorization_url(*, client_id: str, redirect_uri: str, proof: OAuthProof) -> str:
    return (
        APPLE_ISSUER
        + "/auth/authorize?"
        + urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "response_mode": "form_post",
                "scope": "email",
                "state": proof.state,
                "nonce": proof.nonce,
            }
        )
    )


def verify_apple_identity(
    token: str,
    *,
    keys: list[dict[str, object]],
    client_id: str,
    nonce_digest: str,
) -> AppleIdentity:
    if not token or len(token) > 16384 or not client_id or not nonce_digest:
        raise InvalidAppleIdentity()
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
            raise InvalidAppleIdentity()
        matching = [
            key
            for key in keys
            if key.get("kid") == kid
            and key.get("kty") == "RSA"
            and key.get("alg", "RS256") == "RS256"
            and key.get("use", "sig") == "sig"
        ]
        if len(matching) != 1:
            raise InvalidAppleIdentity()
        public_key = PyJWK.from_dict(matching[0], algorithm="RS256").key
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=APPLE_ISSUER,
            leeway=5,
            options={
                "require": ["iss", "sub", "aud", "iat", "exp", "nonce"],
                "strict_aud": True,
            },
        )
        if type(claims["iat"]) is not int or type(claims["exp"]) is not int:
            raise InvalidAppleIdentity()
        if claims["exp"] <= claims["iat"]:
            raise InvalidAppleIdentity()
        nonce = claims["nonce"]
        subject = claims["sub"]
        if not isinstance(nonce, str) or not proof_matches(nonce_digest, nonce):
            raise InvalidAppleIdentity()
        if not isinstance(subject, str) or not 1 <= len(subject) <= 255:
            raise InvalidAppleIdentity()
        email = claims.get("email")
        verified = claims.get("email_verified")
        if (
            not isinstance(email, str)
            or not 1 <= len(email) <= 320
            or not (verified is True or verified == "true")
        ):
            email = None
        return AppleIdentity(subject=subject, email=email)
    except (InvalidTokenError, ValueError, TypeError, KeyError) as exc:
        raise InvalidAppleIdentity() from exc
