# -*- coding: utf-8 -*-

from unittest.mock import Mock, patch

import pycurl
import pytest

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)
from yadisk.sessions.pycurl_session import (
    IterableReader, PycURLResponse, PycURLSession, convert_curl_error, convert_timeout
)
from yadisk.types import TimeoutParameter


@pytest.mark.parametrize(
    ("timeout", "expected"),
    [
        (5, (5, 5)),
        (5.0, (5.0, 5.0)),
        (0, (0.001, 1.0)),
        (0.5, (0.5, 1.0)),
        (1.5, (1.5, 1.5)),
        (None, (4294967, 0)),
        ((None, None), (4294967, 0)),
        ((0, 0.5), (0.001, 1.0)),
        ((2, 3), (2, 3)),
    ],
)
def test_convert_timeout(
    timeout: TimeoutParameter,
    expected: tuple[float, float]
) -> None:
    assert convert_timeout(timeout) == expected


@pytest.mark.parametrize(
    ("error", "expected_type"),
    [
        (
            pycurl.error(pycurl.E_TOO_MANY_REDIRECTS, "test"),
            TooManyRedirectsError,
        ),
        (
            pycurl.error(pycurl.E_COULDNT_CONNECT, "test"),
            YaDiskConnectionError,
        ),
        (
            pycurl.error(pycurl.E_NO_CONNECTION_AVAILABLE, "test"),
            YaDiskConnectionError,
        ),
        (
            pycurl.error(pycurl.E_OPERATION_TIMEDOUT, "test"),
            RequestTimeoutError,
        ),
        (pycurl.error(123456, "test"), RequestError),
    ],
)
def test_convert_curl_error(
    error: pycurl.error,
    expected_type: type[Exception]
) -> None:
    result = convert_curl_error(error)

    assert type(result) is expected_type
    assert str(result) == "test"


def test_convert_curl_error_unexpected() -> None:
    error = pycurl.error("test")

    assert convert_curl_error(error) is error


def test_iterable_reader() -> None:
    reader = IterableReader(iter([b"abc", b"defg"]))

    assert reader.read(5) == b"abcde"
    assert reader.read(5) == b"fg"
    assert reader.read(1) == b""


def test_iterable_reader_readall() -> None:
    assert IterableReader(iter([b"abc", b"defg"])).read(-1) == b"abcdefg"
    assert IterableReader(iter([b"abc", b"defg"])).readall() == b"abcdefg"


def test_response_json_error() -> None:
    curl = Mock()
    curl.getinfo.return_value = 0
    curl.perform_rb.side_effect = pycurl.error(pycurl.E_OPERATION_TIMEDOUT, "test")

    with pytest.raises(RequestTimeoutError, match="test"):
        PycURLResponse(curl, b"").json()


def test_response_download_error() -> None:
    curl = Mock()
    curl.getinfo.return_value = 200
    curl.perform.side_effect = pycurl.error(pycurl.E_COULDNT_CONNECT, "test")

    with pytest.raises(YaDiskConnectionError, match="test"):
        PycURLResponse(curl, b"").download(lambda chunk: None)


def test_send_request_error() -> None:
    curl = Mock()
    curl.perform_rb.side_effect = pycurl.error(pycurl.E_TOO_MANY_REDIRECTS, "test")

    with patch("pycurl.Curl", return_value=curl):
        session = PycURLSession()

        try:
            with pytest.raises(TooManyRedirectsError, match="test"):
                session.send_request("GET", "http://example.com", timeout=5)
        finally:
            session.close()
