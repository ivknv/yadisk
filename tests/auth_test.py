# -*- coding: utf-8 -*-

import os

from typing import Any, cast
from urllib.parse import parse_qs, urlparse

import pytest
import yadisk

confirmation_code = "5320215"

replay_disabled = os.environ.get("PYTHON_YADISK_REPLAY_ENABLED", "1") != "1"
device_id = "test device 123"

# Recording data for these tests requires human intervention
# NOTE: If you re-record these tests, make sure you change the
# application secret afterwards and ensure that none of the captured
# tokens are valid, otherwise you may end up leaking that data

@pytest.mark.skipif(
    replay_disabled,
    reason="this test has to be explicitly modified to be run outside of replay mode"
)
@pytest.mark.usefixtures("record_or_replay")
def test_auth(client: yadisk.Client) -> None:
    token = client.get_token(confirmation_code, device_id=device_id)

    assert client.check_token(token.access_token)
    assert token.refresh_token is not None

    refreshed_token = client.refresh_token(token.refresh_token)

    assert client.check_token(refreshed_token.access_token)
    assert token.refresh_token != refreshed_token.refresh_token

    assert client.revoke_token(refreshed_token.access_token).status == "ok"
    assert not client.check_token(refreshed_token.access_token)

    assert client.revoke_token(token.access_token).status == "ok"
    assert not client.check_token(token.access_token)

@pytest.mark.skipif(
    replay_disabled,
    reason="this test has to be explicitly modified to be run outside of replay mode"
)
@pytest.mark.usefixtures("record_or_replay")
def test_device_code_auth(client: yadisk.Client) -> None:
    device_code = client.get_device_code(device_id=device_id)

    with pytest.raises(yadisk.exceptions.AuthorizationPendingError):
        client.get_token_from_device_code(
            device_code.device_code or "",
            device_id=device_id
        )

    token = client.get_token_from_device_code(
        device_code.device_code or "",
        device_id=device_id
    )

    assert client.check_token(token.access_token)

    assert client.revoke_token(token.access_token).status == "ok"
    assert not client.check_token(token.access_token)

@pytest.mark.skipif(
    replay_disabled,
    reason="this test has to be explicitly modified to be run outside of replay mode"
)
@pytest.mark.usefixtures("record_or_replay")
@pytest.mark.anyio
async def test_auth_async(async_client: yadisk.AsyncClient) -> None:
    token = await async_client.get_token(confirmation_code, device_id="test device 123")

    assert await async_client.check_token(token.access_token)
    assert token.refresh_token is not None

    refreshed_token = await async_client.refresh_token(token.refresh_token)

    assert await async_client.check_token(refreshed_token.access_token)

    assert (await async_client.revoke_token(refreshed_token.access_token)).status == "ok"
    assert not await async_client.check_token(refreshed_token.access_token)

    assert (await async_client.revoke_token(refreshed_token.access_token)).status == "ok"
    assert not await async_client.check_token(token.access_token)

@pytest.mark.skipif(
    replay_disabled,
    reason="this test has to be explicitly modified to be run outside of replay mode"
)
@pytest.mark.usefixtures("record_or_replay")
@pytest.mark.anyio
async def test_device_code_auth_async(async_client: yadisk.AsyncClient) -> None:
    device_code = await async_client.get_device_code(device_id=device_id)

    with pytest.raises(yadisk.exceptions.AuthorizationPendingError):
        await async_client.get_token_from_device_code(
            device_code.device_code or "",
            device_id=device_id
        )

    token = await async_client.get_token_from_device_code(
        device_code.device_code or "",
        device_id=device_id
    )

    assert await async_client.check_token(token.access_token)

    assert (await async_client.revoke_token(token.access_token)).status == "ok"
    assert not await async_client.check_token(token.access_token)


def _parse_auth_url(url: str) -> dict[str, list[str]]:
    parsed_url = urlparse(url)

    assert parsed_url.scheme == "https"
    assert parsed_url.netloc == "oauth.yandex.ru"
    assert parsed_url.path == "/authorize"

    return parse_qs(parsed_url.query)


@pytest.mark.parametrize(
    "client_type",
    [yadisk.Client, yadisk.AsyncClient],
    ids=["Client", "AsyncClient"]
)
@pytest.mark.parametrize(
    "scope, optional_scope, expected_scope, expected_optional_scope",
    [
        ("disk:read disk:write", "disk:read", "disk:read disk:write", "disk:read"),
        (["disk:read", "disk:write"], ["disk:read"], "disk:read disk:write", "disk:read"),
    ],
    ids=["str", "list"]
)
def test_get_auth_url(
    client_type: type[yadisk.Client] | type[yadisk.AsyncClient],
    scope: str | list[str],
    optional_scope: str | list[str],
    expected_scope: str,
    expected_optional_scope: str
) -> None:
    client_id = "test_client_id"
    client = client_type(client_id)

    url = client.get_auth_url(
        "token",
        device_id="test_device_id",
        device_name="test_device_name",
        redirect_uri="https://example.com/callback",
        login_hint="user@example.com",
        scope=scope,
        optional_scope=optional_scope,
        force_confirm=False,
        state="test_state",
        code_challenge="test_code_challenge",
        code_challenge_method="S256",
    )

    assert _parse_auth_url(url) == {
        "response_type": ["token"],
        "client_id": [client_id],
        "force_confirm": ["no"],
        "device_id": ["test_device_id"],
        "device_name": ["test_device_name"],
        "redirect_uri": ["https://example.com/callback"],
        "login_hint": ["user@example.com"],
        "scope": [expected_scope],
        "optional_scope": [expected_optional_scope],
        "state": ["test_state"],
        "code_challenge": ["test_code_challenge"],
        "code_challenge_method": ["S256"],
    }


@pytest.mark.parametrize(
    "client_type",
    [yadisk.Client, yadisk.AsyncClient],
    ids=["Client", "AsyncClient"]
)
@pytest.mark.parametrize(
    "scope, optional_scope, expected_scope, expected_optional_scope",
    [
        ("disk:read disk:write", "disk:read", "disk:read disk:write", "disk:read"),
        (["disk:read", "disk:write"], ["disk:read"], "disk:read disk:write", "disk:read"),
    ],
    ids=["str", "list"]
)
def test_get_code_url(
    client_type: type[yadisk.Client] | type[yadisk.AsyncClient],
    scope: str | list[str],
    optional_scope: str | list[str],
    expected_scope: str,
    expected_optional_scope: str
) -> None:
    client_id = "test_client_id"
    client = client_type(client_id)

    url = client.get_code_url(
        device_id="test_device_id",
        device_name="test_device_name",
        redirect_uri="https://example.com/callback",
        login_hint="user@example.com",
        scope=scope,
        optional_scope=optional_scope,
        force_confirm=False,
        state="test_state",
        code_challenge="test_code_challenge",
        code_challenge_method="S256",
    )

    assert _parse_auth_url(url) == {
        "response_type": ["code"],
        "client_id": [client_id],
        "force_confirm": ["no"],
        "device_id": ["test_device_id"],
        "device_name": ["test_device_name"],
        "redirect_uri": ["https://example.com/callback"],
        "login_hint": ["user@example.com"],
        "scope": [expected_scope],
        "optional_scope": [expected_optional_scope],
        "state": ["test_state"],
        "code_challenge": ["test_code_challenge"],
        "code_challenge_method": ["S256"],
    }

    assert url == client.get_auth_url(
        "code",
        device_id="test_device_id",
        device_name="test_device_name",
        redirect_uri="https://example.com/callback",
        login_hint="user@example.com",
        scope=scope,
        optional_scope=optional_scope,
        force_confirm=False,
        state="test_state",
        code_challenge="test_code_challenge",
        code_challenge_method="S256",
    )


@pytest.mark.parametrize(
    "client_type",
    [yadisk.Client, yadisk.AsyncClient],
    ids=["Client", "AsyncClient"]
)
def test_auth_url_validation_errors(client_type: type[yadisk.Client] | type[yadisk.AsyncClient]) -> None:
    client = client_type("test_client_id")

    with pytest.raises(ValueError, match="type must be either 'code' or 'token'"):
        client.get_auth_url(cast(Any, "invalid"))

    with pytest.raises(ValueError, match="code_challenge_method must be either 'plain' or 'S256'"):
        client.get_auth_url("code", code_challenge_method=cast(Any, "invalid"))

    with pytest.raises(ValueError, match="code_challenge_method must be either 'plain' or 'S256'"):
        client.get_code_url(code_challenge_method=cast(Any, "invalid"))
