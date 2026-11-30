"""Google OIDC signature and claims verification.

Only use a JWKS obtained from Google's trusted HTTPS endpoint by the server.
Untrusted browser input must never choose the JWKS, issuer or client ID.
"""

from dataclasses import dataclass

import jwt
from jwt import InvalidTokenError, PyJWK

from engipilot_ai.modules.identity.social.proof import proof_matches

GOOGLE_ISSUER = "https://accounts.google.com"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"


class InvalidGoogleIdentity(Exception):
    """Google authentication proof is invalid."""


@dataclass(frozen=True, slots=True)
class GoogleIdentity:
    subject: str
    email: str


def verify_google_identity(
    token: str,
    *,
    keys: list[dict[str, object]],
    client_id: str,
    nonce_digest: str,
) -> GoogleIdentity:
    """Validate a signed ID token and return only the minimal identity."""
    if not token or len(token) > 16384 or not client_id or not nonce_digest:
        raise InvalidGoogleIdentity()
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
            raise InvalidGoogleIdentity()
        matching = [
            key
            for key in keys
            if key.get("kid") == kid
            and key.get("kty") == "RSA"
            and key.get("alg", "RS256") == "RS256"
            and key.get("use", "sig") == "sig"
        ]
        if len(matching) != 1:
            raise InvalidGoogleIdentity()
        public_key = PyJWK.from_dict(matching[0], algorithm="RS256").key
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=[GOOGLE_ISSUER, "accounts.google.com"],
            leeway=5,
            options={
                "require": [
                    "iss",
                    "sub",
                    "aud",
                    "iat",
                    "exp",
                    "nonce",
                    "email",
                    "email_verified",
                ],
            },
        )
        audience = claims["aud"]
        authorized_party = claims.get("azp")
        if isinstance(audience, list) and len(audience) > 1:
            if authorized_party != client_id:
                raise InvalidGoogleIdentity()
        if authorized_party is not None and authorized_party != client_id:
            raise InvalidGoogleIdentity()
        if type(claims["iat"]) is not int or type(claims["exp"]) is not int:
            raise InvalidGoogleIdentity()
        if claims["exp"] <= claims["iat"]:
            raise InvalidGoogleIdentity()
        nonce = claims["nonce"]
        if not isinstance(nonce, str) or not proof_matches(nonce_digest, nonce):
            raise InvalidGoogleIdentity()
        subject = claims["sub"]
        email = claims["email"]
        if (
            not isinstance(subject, str)
            or not 1 <= len(subject) <= 255
            or not isinstance(email, str)
            or not 1 <= len(email) <= 320
            or claims["email_verified"] is not True
        ):
            raise InvalidGoogleIdentity()
        return GoogleIdentity(subject=subject, email=email)
    except (InvalidTokenError, ValueError, TypeError, KeyError) as exc:
        raise InvalidGoogleIdentity() from exc
