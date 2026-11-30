"""Provider transport contract tests without real network traffic."""

from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest

from engipilot_ai.modules.identity.social.google import (
    GoogleIdentity,
    InvalidGoogleIdentity,
)
from engipilot_ai.modules.identity.social.google_transport import (
    authorization_url,
    exchange_google_code_sync,
)
from engipilot_ai.modules.identity.social.proof import new_proof, pkce_challenge


def test_google_authorization_url() -> None:
    proof = new_proof()
    url = urlsplit(
        authorization_url(
            client_id="client",
            redirect_uri="https://example.com/callback",
            proof=proof,
        )
    )
    assert url.scheme == "https" and url.netloc == "accounts.google.com"
    query = parse_qs(url.query)
    assert query["state"] == [proof.state]
    assert query["nonce"] == [proof.nonce]
    assert query["code_challenge"] == [pkce_challenge(proof.verifier)]
    assert query["code_challenge_method"] == ["S256"]
    assert query["scope"] == ["openid email"]
    assert "code_verifier" not in query


def test_exchange_uses_fixed_provider_hosts() -> None:
    with (
        patch(
            "engipilot_ai.modules.identity.social.google_transport.request_json",
            side_effect=[{"id_token": "signed"}, {"keys": [{"kid": "key"}]}],
        ) as request,
        patch(
            "engipilot_ai.modules.identity.social.google_transport.verify_google_identity",
            return_value=GoogleIdentity(subject="sub", email="person@example.com"),
        ) as verify,
    ):
        result = exchange_google_code_sync(
            code="code",
            verifier="verifier",
            nonce_digest="nonce-digest",
            client_id="client",
            client_secret="secret",
            redirect_uri="https://example.com/callback",
        )
    assert result.subject == "sub"
    assert request.call_args_list[0].args == ("oauth2.googleapis.com", "/token")
    assert request.call_args_list[0].kwargs["form"]["code_verifier"] == "verifier"
    assert request.call_args_list[1].args == ("www.googleapis.com", "/oauth2/v3/certs")
    verify.assert_called_once_with(
        "signed",
        keys=[{"kid": "key"}],
        client_id="client",
        nonce_digest="nonce-digest",
    )


def test_exchange_rejects_missing_id_token() -> None:
    with (
        patch(
            "engipilot_ai.modules.identity.social.google_transport.request_json",
            return_value={"access_token": "not-an-id-token"},
        ),
        pytest.raises(InvalidGoogleIdentity),
    ):
        exchange_google_code_sync(
            code="code",
            verifier="verifier",
            nonce_digest="nonce-digest",
            client_id="client",
            client_secret="secret",
            redirect_uri="https://example.com/callback",
        )
