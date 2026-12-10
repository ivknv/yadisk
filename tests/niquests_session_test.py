# -*- coding: utf-8 -*-

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, Mock

import pytest
import niquests

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)

from yadisk.sessions._niquests_common import convert_niquests_exception, convert_args_for_niquests
from yadisk.sessions.niquests_session import NiquestsResponse, NiquestsSession
from yadisk.sessions.async_niquests_session import AsyncNiquestsResponse, AsyncNiquestsSession
from yadisk.types import AsyncConsumeCallback


@pytest.mark.parametrize(
    ("exc", "expected_type"),
    [
        (niquests.exceptions.TooManyRedirects("test"), TooManyRedirectsError),
        (niquests.exceptions.Timeout("test"), RequestTimeoutError),
        (niquests.exceptions.ConnectionError("test"), YaDiskConnectionError),
        (niquests.exceptions.RequestException("test"), RequestError),
        (ValueError("some other error"), ValueError),
    ],
)
def test_convert_niquests_exception(
    exc: niquests.RequestException,
    expected_type: type[Exception]
) -> None:
    result = convert_niquests_exception(exc)

    assert type(result) is expected_type
    assert str(result) == str(exc)


def test_convert_args_for_niquests_defaults() -> None:
    result = convert_args_for_niquests(
        {"Authorization": "token"},
        {
            "params": {"limit": 1},
            "headers": {"X-Test": "test"},
            "data": b"data",
        }
    )

    assert result == {
        "params": {"limit": 1},
        "data": b"data",
        "headers": {"authorization": "token", "x-test": "test"},
        "stream": False,
    }


def test_convert_args_for_niquests_overrides() -> None:
    result = convert_args_for_niquests(
        {"Authorization": "token", "X-Test": "old"},
        {
            "timeout": 10,
            "stream": True,
            "headers": {"x-test": "new"},
            "niquests_args": {"allow_redirects": False, "max_redirects": 3},
        }
    )

    assert result == {
        "params": None,
        "data": None,
        "headers": {"authorization": "token", "x-test": "new"},
        "stream": True,
        "timeout": 10,
        "allow_redirects": False,
        "max_redirects": 3,
    }


def test_response_json() -> None:
    response = Mock(status_code=200)
    response.json.return_value = {"name": "test"}

    assert NiquestsResponse(response).json() == {"name": "test"}


def test_response_json_error() -> None:
    response = Mock(status_code=200)
    response.json.side_effect = RuntimeError("test")

    with pytest.raises(ValueError, match="Could not parse JSON: test"):
        NiquestsResponse(response).json()


def test_response_download() -> None:
    response = Mock(status_code=200)
    response.iter_content.return_value = [b"chunk1", b"chunk2"]

    chunks: list[bytes] = []
    NiquestsResponse(response).download(chunks.append)

    assert chunks == [b"chunk1", b"chunk2"]


def test_response_download_error() -> None:
    response = Mock(status_code=200)
    response.iter_content.side_effect = niquests.exceptions.Timeout("test")

    with pytest.raises(RequestTimeoutError, match="test"):
        NiquestsResponse(response).download(lambda chunk: None)


def test_send_request_error() -> None:
    session = NiquestsSession()
    fake_session = Mock()
    fake_session.headers = {}
    fake_session.request.side_effect = niquests.exceptions.Timeout("test")
    session._session = fake_session

    with pytest.raises(RequestTimeoutError, match="test"):
        session.send_request("GET", "http://example.com")


@pytest.mark.anyio
async def test_async_response_json_streaming() -> None:
    response = AsyncMock(spec=niquests.AsyncResponse, status_code=200)
    response.json.return_value = {"name": "test"}

    assert await AsyncNiquestsResponse(response).json() == {"name": "test"}


@pytest.mark.anyio
async def test_async_response_json() -> None:
    response = Mock(spec=niquests.Response, status_code=200)
    response.json.return_value = {"name": "test"}

    assert await AsyncNiquestsResponse(response).json() == {"name": "test"}


@pytest.mark.anyio
async def test_async_response_json_error() -> None:
    response = AsyncMock(spec=niquests.AsyncResponse, status_code=200)
    response.json.side_effect = RuntimeError("test")

    with pytest.raises(ValueError, match="Could not parse JSON: test"):
        await AsyncNiquestsResponse(response).json()


@pytest.mark.anyio
async def test_async_response_download_streaming() -> None:
    response = AsyncMock(spec=niquests.AsyncResponse, status_code=200)

    async def iter_content(chunk_size: int) -> AsyncGenerator[bytes]:
        async def g():
            yield b"chunk1"
            yield b"chunk2"


        return g()

    response.iter_content = iter_content

    chunks: list[bytes] = []
    await AsyncNiquestsResponse(response).download(chunks.append)

    assert chunks == [b"chunk1", b"chunk2"]


@pytest.mark.parametrize("callback_type", ("sync", "async"))
@pytest.mark.anyio
async def test_async_response_download(callback_type: str) -> None:
    expected = [b"chunk1", b"chunk2"]

    response = Mock(spec=niquests.Response, status_code=200)
    response.iter_content.return_value = expected

    chunks: list[bytes] = []
    callback: AsyncConsumeCallback

    if callback_type == "sync":
        callback = chunks.append
    else:
        async def async_callback(chunk: bytes) -> None:
            chunks.append(chunk)

        callback = async_callback

    await AsyncNiquestsResponse(response).download(callback)
    assert chunks == expected


@pytest.mark.anyio
async def test_async_response_download_error() -> None:
    response = AsyncMock(spec=niquests.AsyncResponse, status_code=200)
    response.iter_content.side_effect = niquests.exceptions.Timeout("test")

    with pytest.raises(RequestTimeoutError, match="test"):
        await AsyncNiquestsResponse(response).download(lambda chunk: None)


@pytest.mark.anyio
async def test_async_send_request_error() -> None:
    session = AsyncNiquestsSession()
    fake_session = AsyncMock()
    fake_session.headers = {}
    fake_session.request.side_effect = niquests.exceptions.Timeout("test")
    session._session = fake_session

    with pytest.raises(RequestTimeoutError, match="test"):
        await session.send_request("GET", "http://example.com")


class LazyResponse:
    """Models the public behavior of a multiplexed niquests response:
    `status_code` raises MultiplexingError until the response is gathered."""

    def __init__(self, status_code: int = 200) -> None:
        self._status_code = status_code
        self._gathered = False

    @property
    def status_code(self) -> int:
        if not self._gathered:
            raise niquests.exceptions.MultiplexingError("response is lazy, status code is not available")
        return self._status_code

    def mark_gathered(self) -> None:
        self._gathered = True


@pytest.mark.parametrize("stream", (False, True))
@pytest.mark.anyio
async def test_async_send_request_gathers_lazy_response(stream: bool) -> None:
    session = AsyncNiquestsSession()
    lazy_response = LazyResponse(200)

    async def fake_gather(*responses: LazyResponse) -> None:
        for response in responses:
            response.mark_gathered()

    underlying = Mock()
    underlying.headers = {}
    underlying.request = AsyncMock(return_value=lazy_response)
    underlying.gather = AsyncMock(side_effect=fake_gather)
    session._session = underlying

    response = await session.send_request("GET", "http://example.com", stream=stream)

    assert response.status == 200
    underlying.gather.assert_awaited_once_with(lazy_response)


@pytest.mark.parametrize("stream", (False, True))
def test_send_request_gathers_lazy_response(stream: bool) -> None:
    session = NiquestsSession()
    lazy_response = LazyResponse(200)

    def fake_gather(*responses: LazyResponse) -> None:
        for response in responses:
            response.mark_gathered()

    underlying = Mock()
    underlying.headers = {}
    underlying.request = Mock(return_value=lazy_response)
    underlying.gather = Mock(side_effect=fake_gather)
    session._session = underlying

    response = session.send_request("GET", "http://example.com", stream=stream)

    assert response.status == 200
    underlying.gather.assert_called_once_with(lazy_response)
