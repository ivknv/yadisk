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
from ..utils import CaseInsensitiveDict
from ..types import JSON, ConsumeCallback, HTTPMethod, Headers, Payload
from ._niquests_common import convert_niquests_exception

from typing import Any, Optional

import niquests

__all__ = ["NiquestsSession"]


class NiquestsResponse(Response):
    def __init__(self, response: niquests.Response):
        super().__init__()

        self._response = response
        self.status = self._response.status_code or 0

    def json(self) -> JSON:
        try:
            return self._response.json()
        except RuntimeError as e:
            raise ValueError(f"Could not parse JSON: {e}") from e

    def download(self, consume_callback: ConsumeCallback) -> None:
        try:
            for chunk in self._response.iter_content(8192):
                consume_callback(chunk)
        except niquests.RequestException as e:
            raise convert_niquests_exception(e) from e

    def close(self) -> None:
        self._response.close()


class NiquestsSession(Session):
    """
        .. _niquests: https://pypi.org/project/niquests

        :any:`Session` implementation using the `niquests`_ library.

        All arguments passed in the constructor are directly forwared to :any:`niquests.Session`.

        :ivar niquests_session: underlying instance of :any:`niquests.Session`

        To pass `niquests`-specific arguments from :any:`Client` use :code:`niquests_args` keyword argument.

        Usage example:

        .. code:: python

           import yadisk

           with yadisk.Client(..., session="niquests") as client:
               client.get_meta(
                   "/my_file.txt",
                   n_retries=5,
                   niquests_args={
                       "proxies": {"https": "http://example.com:1234"},
                       "verify": False
                   }
                )
    """

    def __init__(self, *args, **kwargs):
        self._session = niquests.Session(*args, **kwargs)

    @property
    def niquests_session(self) -> niquests.Session:
        return self._session

    def send_request(
        self,
        method: HTTPMethod,
        url: str,
        *,
        params: Optional[dict[str, Any]] = None,
        data: Optional[Payload] = None,
        headers: Optional[Headers] = None,
        stream: bool = False,
        **kwargs
    ) -> Response:
        niquests_headers = CaseInsensitiveDict(self.niquests_session.headers)

        niquests_headers.update(headers or {})

        converted_kwargs: dict[str, Any] = {
            "params": params,
            "data": data,
            "headers": niquests_headers,
            "stream": stream
        }

        if "timeout" in kwargs:
            converted_kwargs["timeout"] = kwargs["timeout"]

        if "niquests_args" in kwargs:
            converted_kwargs.update(kwargs["niquests_args"] or {})

        try:
            resp = self.niquests_session.request(method, url, **converted_kwargs)

            # Ensure we have status code and headers for the response
            self.niquests_session.gather(resp)

            return NiquestsResponse(resp)
        except niquests.exceptions.RequestException as e:
            raise convert_niquests_exception(e) from e

    def close(self) -> None:
        self._session.close()
