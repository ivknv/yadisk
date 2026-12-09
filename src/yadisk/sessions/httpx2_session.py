# -*- coding: utf-8 -*-
# Copyright © 2026 Ivan Konovalov

# This file is part of a Python library yadisk.

# This library is free software; you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published
# by the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

# This library is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Lesser General Public License for more details.

# You should have received a copy of the GNU Lesser General Public License
# along with this library; if not, see <http://www.gnu.org/licenses/>.

from .._session import Session, Response
from ..types import JSON, ConsumeCallback, HTTPMethod

from ._httpx2_common import *

import httpx2

__all__ = ["HTTPX2Session"]


class HTTPX2Response(Response):
    def __init__(self, response: httpx2.Response):
        super().__init__()

        self._response = response
        self.status = response.status_code

    def json(self) -> JSON:
        try:
            self._response.read()
        except httpx2.HTTPError as e:
            raise convert_httpx2_exception(e) from e
        except httpx2.StreamConsumed as e:
            raise ValueError(f"Could not parse JSON: {e}") from e

        return self._response.json()

    def download(self, consume_callback: ConsumeCallback) -> None:
        try:
            for chunk in self._response.iter_bytes(8192):
                consume_callback(chunk)
        except httpx2.HTTPError as e:
            raise convert_httpx2_exception(e) from e

    def close(self) -> None:
        self._response.close()


class HTTPX2Session(Session):
    """
        .. _httpx2: https://pypi.org/project/httpx2

        :any:`Session` implementation using the `httpx2`_ library.

        .. _httpx2.Client: https://pydantic.dev/docs/httpx2/api/api/#client

        All arguments passed in the constructor are directly forwared to `httpx2.Client`_.

        :ivar httpx2_client: underlying instance of `httpx2.Client`_

        To pass `httpx2`-specific arguments from :any:`Client` use :code:`httpx2_args` keyword argument.

        Usage example:

        .. code:: python

           import yadisk

           with yadisk.Client(..., session="httpx2") as client:
               client.get_meta(
                   "/my_file.txt",
                   n_retries=5,
                   httpx2_args={
                       "proxy": "http://localhost:11234",
                       "verify": False,
                       "max_redirects": 10
                   }
                )
    """
    def __init__(self, *args, **kwargs):
        self._client = httpx2.Client(*args, **kwargs)
        self._client.follow_redirects = True

    @property
    def httpx2_client(self) -> httpx2.Client:
        return self._client

    def send_request(self, method: HTTPMethod, url: str, **kwargs) -> Response:
        request_kwargs, send_kwargs = convert_args_for_httpx2(self._client, kwargs)

        try:
            request = self._client.build_request(method, url, **request_kwargs)
            return HTTPX2Response(self._client.send(request, **send_kwargs))
        except httpx2.HTTPError as e:
            raise convert_httpx2_exception(e) from e

    def close(self) -> None:
        self._client.close()
