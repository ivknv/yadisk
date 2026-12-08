# -*- coding: utf-8 -*-

from unittest.mock import Mock

import pytest
import requests

from yadisk.exceptions import (
    RequestError, RequestTimeoutError, TooManyRedirectsError, YaDiskConnectionError
)
from yadisk.sessions.requests_session import (
    RequestsResponse, RequestsSession, convert_requests_exception
)


@pytest.mark.parametrize(
    ("exc", "expected_type"),
    [
        (requests.exceptions.TooManyRedirects("test"), TooManyRedirectsError),
        (requests.exceptions.Timeout("test"), RequestTimeoutError),
        (requests.exceptions.ConnectionError("test"), YaDiskConnectionError),
        (requests.exceptions.RequestException("test"), RequestError),
        (ValueError("some other error"), ValueError),
    ],
)
def test_convert_requests_exception(
    exc: requests.RequestException,
    expected_type: type[Exception]
) -> None:
    result = convert_requests_exception(exc)

    assert type(result) is expected_type
    assert str(result) == str(exc)


def test_response_json() -> None:
    response = Mock(status_code=200)
    response.json.return_value = {"name": "test"}

    assert RequestsResponse(response).json() == {"name": "test"}


def test_response_json_error() -> None:
    response = Mock(status_code=200)
    response.json.side_effect = RuntimeError("test")

    with pytest.raises(ValueError, match="Could not parse JSON: test"):
        RequestsResponse(response).json()


def test_response_download() -> None:
    response = Mock(status_code=200)
    response.iter_content.return_value = [b"chunk1", b"chunk2"]

    chunks: list[bytes] = []
    RequestsResponse(response).download(chunks.append)

    assert chunks == [b"chunk1", b"chunk2"]


def test_response_download_error() -> None:
    response = Mock(status_code=200)
    response.iter_content.side_effect = requests.exceptions.Timeout("test")

    with pytest.raises(RequestTimeoutError, match="test"):
        RequestsResponse(response).download(lambda chunk: None)


def test_send_request_error() -> None:
    session = RequestsSession()
    fake_session = Mock()
    fake_session.headers = {}
    fake_session.request.side_effect = requests.exceptions.Timeout("test")
    session._local.session = fake_session

    with pytest.raises(RequestTimeoutError, match="test"):
        session.send_request("GET", "http://example.com")
