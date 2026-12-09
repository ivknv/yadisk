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

from typing import Any, Optional, Union

from ..exceptions import (
    RequestError, TooManyRedirectsError,
    RequestTimeoutError, YaDiskConnectionError
)

from ..types import TimeoutParameter
from .. import settings

import httpx2

__all__ = ["convert_args_for_httpx2", "convert_httpx2_exception", "convert_timeout"]


def convert_httpx2_exception(exc: httpx2.HTTPError) -> Union[RequestError, httpx2.HTTPError]:
    if isinstance(exc, httpx2.TooManyRedirects):
        return TooManyRedirectsError(str(exc))
    elif isinstance(exc, httpx2.TimeoutException):
        return RequestTimeoutError(str(exc))
    elif isinstance(exc, httpx2.ConnectError):
        return YaDiskConnectionError(str(exc))
    elif isinstance(exc, httpx2.HTTPError):
        return RequestError(str(exc))
    else:
        return exc


def convert_timeout(timeout: TimeoutParameter) -> Optional[httpx2.Timeout]:
    if timeout is ...:
        return convert_timeout(settings.DEFAULT_TIMEOUT)
    elif timeout is None:
        return None
    elif isinstance(timeout, (int, float)):
        return httpx2.Timeout(timeout)

    connect, read = timeout

    return httpx2.Timeout(connect=connect, pool=connect, read=read, write=read)


def convert_args_for_httpx2(
    session: Union[httpx2.Client, httpx2.AsyncClient],
    kwargs: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    request_kwargs = {
        "params": kwargs.get("params"),
        "headers": kwargs.get("headers"),
        "content": kwargs.get("data"),
        "timeout": session.timeout
    }

    if "timeout" in kwargs:
        request_kwargs["timeout"] = convert_timeout(kwargs["timeout"])

    send_kwargs = {"stream": kwargs.get("stream", False)}

    if "httpx2_args" in kwargs:
        httpx2_args = dict(kwargs["httpx2_args"] or {})

        for key in ("stream", "auth", "follow_redirects"):
            if key in httpx2_args:
                send_kwargs[key] = httpx2_args.pop(key)

        request_kwargs.update(httpx2_args)

    return request_kwargs, send_kwargs
