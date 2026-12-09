# -*- coding: utf-8 -*-

from typing import Any
from unittest.mock import AsyncMock, Mock

import httpx2
import pytest

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)
from yadisk.sessions._httpx2_common import (
    convert_args_for_httpx2, convert_httpx2_exception, convert_timeout
)
from yadisk.sessions.async_httpx2_session import AsyncHTTPX2Response, AsyncHTTPX2Session
from yadisk.sessions.httpx2_session import HTTPX2Response, HTTPX2Session
from yadisk.types import TimeoutParameter


@pytest.mark.parametrize(
    ("timeout", "expected"),
    [
        (10, (10, 10, 10, 10)),
        (10.5, (10.5, 10.5, 10.5, 10.5)),
        ((5, 25), (5, 25, 25, 5)),
    ],
)
def test_convert_timeout(
    timeout: TimeoutParameter,
    expected: tuple[float, float, float, float]
) -> None:
    result = convert_timeout(timeout)

    assert isinstance(result, httpx2.Timeout)
    assert (result.connect, result.read, result.write, result.pool) == expected


def test_convert_timeout_none() -> None:
    assert convert_timeout(None) is None


@pytest.mark.parametrize(
    ("exc", "expected_type"),
    [
        (httpx2.TooManyRedirects("test"), TooManyRedirectsError),
        (httpx2.TimeoutException("test"), RequestTimeoutError),
        (httpx2.ConnectError("test"), YaDiskConnectionError),
        (httpx2.HTTPError("test"), RequestError),
        (ValueError("some other error"), ValueError),
    ],
)
def test_convert_httpx2_exception(
    exc: httpx2.HTTPError,
    expected_type: type[Exception]
) -> None:
    result = convert_httpx2_exception(exc)

    assert type(result) is expected_type
    assert str(result) == str(exc)


def test_convert_args_for_httpx2_defaults() -> None:
    timeout = httpx2.Timeout(10)
    session = Mock(timeout=timeout)

    request_kwargs, send_kwargs = convert_args_for_httpx2(session, {
        "params": {"limit": 1},
        "headers": {"X-Test": "test"},
        "data": b"data",
    })

    assert request_kwargs == {
        "params": {"limit": 1},
        "headers": {"X-Test": "test"},
        "content": b"data",
        "timeout": timeout,
    }
    assert send_kwargs == {"stream": False}


def test_convert_args_for_httpx2_overrides() -> None:
    session = Mock(timeout=httpx2.Timeout(10))

    request_kwargs, send_kwargs = convert_args_for_httpx2(session, {
        "timeout": (5, 25),
        "stream": True,
        "httpx2_args": {
            "stream": False,
            "auth": ("user", "password"),
            "follow_redirects": False,
            "max_redirects": 3,
        },
    })

    assert request_kwargs == {
        "params": None,
        "headers": None,
        "content": None,
        "timeout": convert_timeout((5, 25)),
        "max_redirects": 3,
    }
    assert send_kwargs == {
        "stream": False,
        "auth": ("user", "password"),
        "follow_redirects": False,
    }


def test_response_json_error() -> None:
    response = Mock(status_code=200)
    response.read.side_effect = httpx2.ConnectError("test")

    with pytest.raises(YaDiskConnectionError, match="test"):
        HTTPX2Response(response).json()


def test_response_json_stream_consumed() -> None:
    response = Mock(status_code=200)
    response.read.side_effect = httpx2.StreamConsumed()

    with pytest.raises(ValueError, match="Could not parse JSON"):
        HTTPX2Response(response).json()


def test_response_download_error() -> None:
    response = Mock(status_code=200)
    response.iter_bytes.side_effect = httpx2.TimeoutException("test")

    with pytest.raises(RequestTimeoutError, match="test"):
        HTTPX2Response(response).download(lambda chunk: None)


def test_send_request_error() -> None:
    session: Any = object.__new__(HTTPX2Session)
    session._client = Mock(timeout=httpx2.Timeout(10))
    session._client.build_request.side_effect = httpx2.ConnectError("test")

    with pytest.raises(YaDiskConnectionError, match="test"):
        session.send_request("GET", "http://example.com")


@pytest.mark.anyio
async def test_async_response_json_error() -> None:
    response = Mock(status_code=200)
    response.aread = AsyncMock(side_effect=httpx2.ConnectError("test"))

    with pytest.raises(YaDiskConnectionError, match="test"):
        await AsyncHTTPX2Response(response).json()


@pytest.mark.anyio
async def test_async_response_download_error() -> None:
    async def chunks():
        yield b"chunk"
        raise httpx2.TimeoutException("test")

    response = Mock(status_code=200)
    response.aiter_bytes.return_value = chunks()

    with pytest.raises(RequestTimeoutError, match="test"):
        await AsyncHTTPX2Response(response).download(lambda chunk: None)


@pytest.mark.anyio
async def test_async_send_request_error() -> None:
    session: Any = object.__new__(AsyncHTTPX2Session)
    session._session = Mock(timeout=httpx2.Timeout(10))
    session._session.build_request.side_effect = httpx2.ConnectError("test")

    with pytest.raises(YaDiskConnectionError, match="test"):
        await session.send_request("GET", "http://example.com")
