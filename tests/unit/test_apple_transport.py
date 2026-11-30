"""Apple transport tests never contact the provider."""

from unittest.mock import patch

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from engipilot_ai.modules.identity.social.apple import (
    AppleIdentity,
    InvalidAppleIdentity,
)
from engipilot_ai.modules.identity.social.apple_transport import (
    exchange_apple_code_sync,
)
from engipilot_ai.modules.identity.social.google import InvalidGoogleIdentity


def exchange(code: str = "code") -> AppleIdentity:
    return exchange_apple_code_sync(
        code=code,
        nonce_digest="digest",
        client_id="service",
        team_id="team",
        key_id="key",
        key=ec.generate_private_key(ec.SECP256R1()),
        redirect_uri="https://example.com/callback",
    )


def test_fixed_apple_exchange() -> None:
    with (
        patch(
            "engipilot_ai.modules.identity.social.apple_transport.request_json",
            side_effect=[{"id_token": "signed"}, {"keys": [{"kid": "key"}]}],
        ) as request,
        patch(
            "engipilot_ai.modules.identity.social.apple_transport.verify_apple_identity",
            return_value=AppleIdentity(subject="subject", email=None),
        ) as verify,
    ):
        assert exchange().subject == "subject"
    assert request.call_args_list[0].args == ("appleid.apple.com", "/auth/token")
    form = request.call_args_list[0].kwargs["form"]
    assert form["grant_type"] == "authorization_code"
    assert form["client_id"] == "service"
    assert form["code"] == "code"
    assert "code_verifier" not in form
    assert len(form["client_secret"].split(".")) == 3
    assert request.call_args_list[1].args == ("appleid.apple.com", "/auth/keys")
    verify.assert_called_once_with(
        "signed", keys=[{"kid": "key"}], client_id="service", nonce_digest="digest"
    )


@pytest.mark.parametrize(
    "responses",
    [
        [{"access_token": "opaque"}],
        [{"id_token": "signed"}, {"keys": "invalid"}],
        [{"id_token": "signed"}, {"keys": [123]}],
        [InvalidGoogleIdentity()],
    ],
)
def test_rejects_invalid_provider_response(responses: list[object]) -> None:
    with (
        patch(
            "engipilot_ai.modules.identity.social.apple_transport.request_json",
            side_effect=responses,
        ),
        pytest.raises(InvalidAppleIdentity),
    ):
        exchange()


@pytest.mark.parametrize("code", ["", "x" * 4097])
def test_rejects_invalid_code_before_network(code: str) -> None:
    with (
        patch(
            "engipilot_ai.modules.identity.social.apple_transport.request_json"
        ) as request,
        pytest.raises(InvalidAppleIdentity),
    ):
        exchange(code)
    request.assert_not_called()
