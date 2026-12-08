# -*- coding: utf-8 -*-

from unittest.mock import Mock

import aiohttp
import pytest

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)
from yadisk.sessions.aiohttp_session import convert_aiohttp_exception, convert_timeout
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
