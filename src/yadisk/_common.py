# -*- coding: utf-8 -*-
# Copyright © 2024 Ivan Konovalov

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

import datetime
import inspect

from typing import Literal, Optional, TypeVar, Any, Union
from collections.abc import Callable, Iterable
from urllib.parse import urlencode

from .types import TimeoutParameter
from . import settings

__all__ = [
    "bool_or_error",
    "dict_or_error",
    "ensure_path_has_scheme",
    "float_or_error",
    "int_or_error",
    "is_default_timeout",
    "is_operation_link",
    "is_public_resource_link",
    "is_resource_link",
    "remove_path_scheme",
    "str_or_dict_or_error",
    "str_or_error",
    "typed_list",
    "yandex_date"
]

T = TypeVar("T", bound=Callable)


def typed_list(datatype: T) -> Callable[[Optional[list]], list[T]]:
    def list_factory(iterable: Optional[list] = None) -> list[T]:
        if iterable is None:
            return []

        if not isinstance(iterable, list):
            raise ValueError(f"Expected a list, got {type(iterable)}")

        return [datatype(i) for i in iterable]

    return list_factory


def int_or_error(x: Any) -> int:
    if not isinstance(x, int):
        raise ValueError(f"{repr(x)} is not an integer")

    return x


def float_or_error(x: Any) -> float:
    if not isinstance(x, (float, int)):
        raise ValueError(f"{repr(x)} is not a float")

    return x


def str_or_error(x: Any) -> str:
    if not isinstance(x, str):
        raise ValueError(f"{repr(x)} is not a string")

    return x


def bool_or_error(x: Any) -> bool:
    if not isinstance(x, bool):
        raise ValueError(f"{repr(x)} is not a boolean value")

    return x


def dict_or_error(x: Any) -> dict:
    if not isinstance(x, dict):
        raise ValueError(f"{repr(x)} is not a dict")

    return x


def str_or_dict_or_error(x: Any) -> Union[str, dict]:
    if not isinstance(x, (str, dict)):
        raise ValueError(f"{repr(x)} is not a string nor a dict")

    return x


def yandex_date(string: str) -> datetime.datetime:
    return datetime.datetime.strptime(string[:-3] + string[-2:], "%Y-%m-%dT%H:%M:%S%z")


def _is_endpoint_link(link: str, base_endpoint_url: str) -> bool:
    link_scheme, _, link = link.partition("://")
    endpoint_scheme, _, base_endpoint_url = base_endpoint_url.partition("://")

    if link_scheme not in ("http", "https") or endpoint_scheme not in ("http", "https"):
        return False

    if not base_endpoint_url.endswith("/") and not base_endpoint_url.endswith("?"):
        base_endpoint_url += "/"

    return link.startswith(base_endpoint_url)


def is_operation_link(link: str) -> bool:
    return _is_endpoint_link(link, f"{settings.BASE_API_URL}/v1/disk/operations/")


def is_resource_link(url: str) -> bool:
    return _is_endpoint_link(url, f"{settings.BASE_API_URL}/v1/disk/resources?")


def is_public_resource_link(url: str) -> bool:
    return _is_endpoint_link(url, f"{settings.BASE_API_URL}/v1/disk/public/resources?")


KNOWN_SCHEMAS = ("disk:", "trash:", "app:", "photounlim:")


def ensure_path_has_scheme(path: str, default_scheme: str = "disk") -> str:
    # Modifies path to always have a scheme (disk:/, trash:/ or app:/).
    # Without the scheme Yandex.Disk won't let you upload filenames with the ':' character.
    # See https://github.com/ivknv/yadisk/issues/26 for more details

    if path in KNOWN_SCHEMAS:
        return default_scheme + ":/" + path

    if path.startswith("/"):
        return default_scheme + ":" + path

    if any(path.startswith(scheme + "/") for scheme in KNOWN_SCHEMAS):
        return path

    return default_scheme + ":/" + path


def remove_path_scheme(path: str) -> tuple[str, str]:
    """
        Remove scheme from path.

        :param path: `str`, path to remove the scheme from

        :returns: `tuple[str, str]`, removed scheme (without `:/`) and the path without it
    """

    if path.startswith("/") or path in KNOWN_SCHEMAS:
        return "", path

    if any(path.startswith(scheme + "/") for scheme in KNOWN_SCHEMAS):
        scheme, _sep, path = path.partition(":/")

        return scheme, path

    return "", path


def is_async_func(func: Any) -> bool:
    return inspect.isgeneratorfunction(func) or inspect.iscoroutinefunction(func)


def is_default_timeout(timeout: TimeoutParameter) -> bool:
    return timeout is ...


def get_auth_url(
    client_id:             str,
    type:                  Literal["code"] | Literal["token"],
    device_id:             str | None = None,
    device_name:           str | None = None,
    redirect_uri:          str | None = None,
    login_hint:            str | None = None,
    scope:                 str | Iterable[str] | None = None,
    optional_scope:        str | Iterable[str] | None = None,
    force_confirm:         bool = True,
    state:                 str | None = None,
    code_challenge:        str | None = None,
    code_challenge_method: Literal["plain"] | Literal["S256"] | None = None,
    display:               None = None
) -> str:
    if type not in ("code", "token"):
        raise ValueError("type must be either 'code' or 'token'")

    if code_challenge_method not in (None, "plain", "S256"):
        raise ValueError("code_challenge_method must be either 'plain' or 'S256'")

    params = {"response_type": type,
              "client_id":     client_id,
              "force_confirm": "yes" if force_confirm else "no"}

    if device_id is not None:
        params["device_id"] = device_id

    if device_name is not None:
        params["device_name"] = device_name

    if redirect_uri is not None:
        params["redirect_uri"] = redirect_uri

    if login_hint is not None:
        params["login_hint"] = login_hint

    if scope is not None:
        if not isinstance(scope, str):
            scope = " ".join(scope)

        params["scope"] = scope

    if optional_scope is not None:
        if not isinstance(optional_scope, str):
            optional_scope = " ".join(optional_scope)

        params["optional_scope"] = optional_scope

    if state is not None:
        params["state"] = state

    if code_challenge is not None:
        params["code_challenge"] = code_challenge

    if code_challenge_method is not None:
        params["code_challenge_method"] = code_challenge_method

    return "https://oauth.yandex.ru/authorize?" + urlencode(params)
