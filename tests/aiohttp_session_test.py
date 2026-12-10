# -*- coding: utf-8 -*-

from typing import Any
from unittest.mock import AsyncMock, Mock

import aiohttp
import pytest

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)
from yadisk.sessions.aiohttp_session import (
    AIOHTTPResponse, AIOHTTPSession, convert_aiohttp_exception, convert_timeout
)
from yadisk.types import TimeoutParameter


@pytest.mark.parametrize(
    ("timeout", "connect", "read"),
    [
        (10, 10, 10),
        (10.5, 10.5, 10.5),
        ((5, 25), 5, 25),
    ],
)
def test_convert_timeout(timeout: TimeoutParameter, connect: float, read: float) -> None:
    result = convert_timeout(timeout)

    assert isinstance(result, aiohttp.ClientTimeout)
    assert result.total is None
    assert result.sock_connect == connect
    assert result.sock_read == read


def test_convert_timeout_none() -> None:
    assert convert_timeout(None) is None


@pytest.mark.parametrize(
    ("exc", "expected_type"),
    [
        (
            aiohttp.TooManyRedirects(Mock(real_url="http://example.com"), tuple()),
            TooManyRedirectsError,
        ),
        (aiohttp.ServerTimeoutError("test"), RequestTimeoutError),
        (aiohttp.ClientConnectionError("test"), YaDiskConnectionError),
        (aiohttp.ClientError("test"), RequestError),
        (ValueError("some other error"), ValueError)
    ],
)
def test_convert_aiohttp_exception(
    exc: aiohttp.ClientError,
    expected_type: type[Exception]
) -> None:
    result = convert_aiohttp_exception(exc)

    assert type(result) is expected_type
    assert str(result) == str(exc)


@pytest.mark.anyio
async def test_response_json_error() -> None:
    response = Mock(status=200, json=AsyncMock(side_effect=aiohttp.ServerTimeoutError("test")))

    with pytest.raises(RequestTimeoutError, match="test"):
        await AIOHTTPResponse(response).json()


@pytest.mark.anyio
async def test_response_json_content_type_error() -> None:
    response = Mock(status=200, json=AsyncMock(side_effect=aiohttp.ContentTypeError(Mock(), ())))

    with pytest.raises(ValueError, match="Expected Content-Type: application/json"):
        await AIOHTTPResponse(response).json()


@pytest.mark.anyio
async def test_response_download_error() -> None:
    async def chunks():
        yield b"chunk"
        raise aiohttp.ClientConnectionError("test")

    content = Mock()
    content.iter_chunked.return_value = chunks()
    response = Mock(status=200, content=content)

    with pytest.raises(YaDiskConnectionError, match="test"):
        await AIOHTTPResponse(response).download(lambda chunk: None)


@pytest.mark.anyio
async def test_send_request_error() -> None:
    session: Any = object.__new__(AIOHTTPSession)
    session._session = Mock()
    session._session.request = AsyncMock(side_effect=aiohttp.ClientConnectionError("test"))

    with pytest.raises(YaDiskConnectionError, match="test"):
        await session.send_request("GET", "http://example.com", timeout=5)
