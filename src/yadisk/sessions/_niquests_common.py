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

from ..exceptions import (
    RequestError, TooManyRedirectsError,
    RequestTimeoutError, YaDiskConnectionError
)

import niquests

__all__ = ["convert_niquests_exception"]


def convert_niquests_exception(exc: niquests.RequestException) -> RequestError | niquests.RequestException:
    if isinstance(exc, niquests.exceptions.TooManyRedirects):
        return TooManyRedirectsError(str(exc))
    elif isinstance(exc, niquests.exceptions.Timeout):
        return RequestTimeoutError(str(exc))
    elif isinstance(exc, niquests.exceptions.ConnectionError):
        return YaDiskConnectionError(str(exc))
    elif isinstance(exc, niquests.RequestException):
        return RequestError(str(exc))
    else:
        return exc
