# -*- coding: utf-8 -*-

from unittest.mock import Mock

import httpx
import pytest

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)
from yadisk.sessions._httpx_common import (
    convert_args_for_httpx, convert_httpx_exception, convert_timeout
)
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

    assert isinstance(result, httpx.Timeout)
    assert (result.connect, result.read, result.write, result.pool) == expected


def test_convert_timeout_none() -> None:
    assert convert_timeout(None) is None


@pytest.mark.parametrize(
    ("exc", "expected_type"),
    [
        (httpx.TooManyRedirects("test"), TooManyRedirectsError),
        (httpx.TimeoutException("test"), RequestTimeoutError),
        (httpx.ConnectError("test"), YaDiskConnectionError),
        (httpx.HTTPError("test"), RequestError),
        (ValueError("some other error"), ValueError),
    ],
)
def test_convert_httpx_exception(
    exc: httpx.HTTPError,
    expected_type: type[Exception]
) -> None:
    result = convert_httpx_exception(exc)

    assert type(result) is expected_type
    assert str(result) == str(exc)


def test_convert_args_for_httpx_defaults() -> None:
    timeout = httpx.Timeout(10)
    session = Mock(timeout=timeout)

    request_kwargs, send_kwargs = convert_args_for_httpx(session, {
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


def test_convert_args_for_httpx_overrides() -> None:
    session = Mock(timeout=httpx.Timeout(10))

    request_kwargs, send_kwargs = convert_args_for_httpx(session, {
        "timeout": (5, 25),
        "stream": True,
        "httpx_args": {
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
