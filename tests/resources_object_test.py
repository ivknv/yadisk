# -*- coding: utf-8 -*-

import inspect
from collections.abc import AsyncGenerator
from typing import Any

import pytest

import yadisk
from yadisk.objects import (
    AsyncResourceLinkObject,
    AsyncResourceObject,
    AsyncTrashResourceObject,
    SyncResourceLinkObject,
    SyncResourceObject,
    SyncTrashResourceObject,
)
from yadisk.objects._resources import (
    AsyncResourceObjectMethodsMixin,
    ResourceObjectMethodsMixin,
)

SENTINEL = object()


def make_sync_resource(client: Any = None, **fields: Any) -> SyncResourceObject:
    data = {"path": "/folder"}
    data.update(fields)
    return SyncResourceObject(data, yadisk=client)


def make_async_resource(client: Any = None, **fields: Any) -> AsyncResourceObject:
    data = {"path": "/folder"}
    data.update(fields)
    return AsyncResourceObject(data, yadisk=client)


def make_sync_trash_resource(client: Any = None, **fields: Any) -> SyncTrashResourceObject:
    data = {"path": "/trash/folder"}
    data.update(fields)
    return SyncTrashResourceObject(data, yadisk=client)


def make_async_trash_resource(client: Any = None, **fields: Any) -> AsyncTrashResourceObject:
    data = {"path": "/trash/folder"}
    data.update(fields)
    return AsyncTrashResourceObject(data, yadisk=client)


def async_gen(items: list[Any]) -> AsyncGenerator[Any, None]:
    async def generator() -> AsyncGenerator[Any, None]:
        for item in items:
            yield item

    return generator()


async def invoke_async(obj: Any, method: str, *args: Any, **kwargs: Any) -> Any:
    result = getattr(obj, method)(*args, **kwargs)

    if inspect.isasyncgen(result):
        return [item async for item in result]

    return await result


def own_public_methods(cls: type) -> set[str]:
    return {
        name
        for name, value in cls.__dict__.items()
        if not name.startswith("_") and callable(value)
    }


RESOURCE_METHODS = {
    "copy",
    "download",
    "exists",
    "get_download_link",
    "get_meta",
    "get_public_available_settings",
    "get_public_meta",
    "get_public_settings",
    "get_type",
    "get_upload_link",
    "get_upload_link_object",
    "is_dir",
    "is_file",
    "listdir",
    "makedirs",
    "mkdir",
    "move",
    "patch",
    "public_listdir",
    "publish",
    "remove",
    "rename",
    "unpublish",
    "update_public_settings",
    "upload",
    "upload_url",
}


def test_all_resource_methods_are_tested() -> None:
    assert own_public_methods(ResourceObjectMethodsMixin) == RESOURCE_METHODS
    assert own_public_methods(AsyncResourceObjectMethodsMixin) == RESOURCE_METHODS


TRASH_METHODS = {
    "exists",
    "get_meta",
    "get_type",
    "is_dir",
    "is_file",
    "listdir",
    "remove",
    "restore",
}


def test_all_trash_methods_are_tested() -> None:
    assert own_public_methods(SyncTrashResourceObject) == TRASH_METHODS
    assert own_public_methods(AsyncTrashResourceObject) == TRASH_METHODS


# (object method, client method)
PATH_METHODS = (
    ("get_meta", "get_meta"),
    ("exists", "exists"),
    ("get_type", "get_type"),
    ("is_dir", "is_dir"),
    ("is_file", "is_file"),
    ("get_upload_link", "get_upload_link"),
    ("get_upload_link_object", "get_upload_link_object"),
    ("get_download_link", "get_download_link"),
    ("publish", "publish"),
    ("unpublish", "unpublish"),
    ("get_public_settings", "get_public_settings"),
    ("get_public_available_settings", "get_public_available_settings"),
    ("mkdir", "mkdir"),
    ("makedirs", "makedirs"),
    ("remove", "remove"),
)


@pytest.mark.parametrize("method, client_method", PATH_METHODS)
def test_sync_path_delegation(mocker: Any, method: str, client_method: str) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client)
    getattr(client, client_method).return_value = SENTINEL

    result = getattr(obj, method)("child", marker="value")

    assert result is SENTINEL
    getattr(client, client_method).assert_called_once_with("/folder/child", marker="value")


@pytest.mark.anyio
@pytest.mark.parametrize("method, client_method", PATH_METHODS)
async def test_async_path_delegation(mocker: Any, method: str, client_method: str) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client)
    getattr(client, client_method).return_value = SENTINEL

    result = await getattr(obj, method)("child", marker="value")

    assert result is SENTINEL
    getattr(client, client_method).assert_called_once_with("/folder/child", marker="value")


TRASH_PATH_METHODS = (
    ("get_meta", "get_trash_meta"),
    ("exists", "trash_exists"),
    ("get_type", "get_trash_type"),
    ("is_dir", "is_trash_dir"),
    ("is_file", "is_trash_file"),
    ("remove", "remove_trash"),
)


@pytest.mark.parametrize("method, client_method", TRASH_PATH_METHODS)
def test_sync_trash_path_delegation(mocker: Any, method: str, client_method: str) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_trash_resource(client)
    getattr(client, client_method).return_value = SENTINEL

    result = getattr(obj, method)("child", marker="value")

    assert result is SENTINEL
    getattr(client, client_method).assert_called_once_with("/trash/folder/child", marker="value")


@pytest.mark.anyio
@pytest.mark.parametrize("method, client_method", TRASH_PATH_METHODS)
async def test_async_trash_path_delegation(mocker: Any, method: str, client_method: str) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_trash_resource(client)
    getattr(client, client_method).return_value = SENTINEL

    result = await getattr(obj, method)("child", marker="value")

    assert result is SENTINEL
    getattr(client, client_method).assert_called_once_with("/trash/folder/child", marker="value")


PUBLIC_METHODS = (
    ("get_public_meta", "get_public_meta"),
    ("public_listdir", "public_listdir"),
)


@pytest.mark.parametrize("method, client_method", PUBLIC_METHODS)
@pytest.mark.parametrize("field", ("public_key", "public_url"))
def test_sync_public_delegation(mocker: Any, method: str, client_method: str, field: str) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client, **{field: "public-id"})
    getattr(client, client_method).return_value = SENTINEL

    result = getattr(obj, method)(marker="value")

    assert result is SENTINEL
    getattr(client, client_method).assert_called_once_with("public-id", marker="value")


@pytest.mark.anyio
@pytest.mark.parametrize("field", ("public_key", "public_url"))
async def test_async_get_public_meta_delegation(mocker: Any, field: str) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client, **{field: "public-id"})
    client.get_public_meta.return_value = SENTINEL

    result = await obj.get_public_meta(marker="value")

    assert result is SENTINEL
    client.get_public_meta.assert_called_once_with("public-id", marker="value")


@pytest.mark.anyio
@pytest.mark.parametrize("field", ("public_key", "public_url"))
async def test_async_public_listdir_delegation(mocker: Any, field: str) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client, **{field: "public-id"})
    client.public_listdir.return_value = async_gen([SENTINEL])

    result = [item async for item in obj.public_listdir(marker="value")]

    assert result == [SENTINEL]
    client.public_listdir.assert_called_once_with("public-id", marker="value")


@pytest.mark.parametrize(
    "path, relative_path, expected",
    (
        ("/folder", None, "/folder"),
        ("/folder", "", "/folder"),
        ("/folder", "child", "/folder/child"),
        ("/folder", "/absolute", "/absolute"),
        ("disk:/folder", "child", "disk:/folder/child"),
    ),
)
def test_sync_path_composition(
    mocker: Any, path: str, relative_path: str | None, expected: str
) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client, path=path)

    obj.get_meta(relative_path)

    client.get_meta.assert_called_once_with(expected)


# (object method, client method, argument, whether path goes first, whether argument goes first)
ARG_METHODS = (
    ("upload", "upload", "file", False, True),
    ("upload_url", "upload_url", "https://example.com/file", False, True),
    ("patch", "patch", {"custom": "value"}, True, False),
    ("update_public_settings", "update_public_settings", {"read_only": True}, True, False),
    ("move", "move", "/destination", True, False),
    ("rename", "rename", "new-name.txt", True, False),
    ("copy", "copy", "/destination", True, False),
    ("download", "download", "/tmp/destination", True, False),
)


@pytest.mark.parametrize("method, client_method, argument, path_first, argument_first", ARG_METHODS)
@pytest.mark.parametrize("with_relative_path", (False, True))
def test_sync_argument_delegation(
    mocker: Any,
    method: str,
    client_method: str,
    argument: Any,
    path_first: bool,
    argument_first: bool,
    with_relative_path: bool,
) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client)
    getattr(client, client_method).return_value = SENTINEL

    if with_relative_path:
        if argument_first:
            result = getattr(obj, method)(argument, "child", marker="value")
        else:
            result = getattr(obj, method)("child", argument, marker="value")
        expected_path = "/folder/child"
    else:
        result = getattr(obj, method)(argument, marker="value")
        expected_path = "/folder"

    assert result is SENTINEL
    expected_args = (expected_path, argument) if path_first else (argument, expected_path)
    getattr(client, client_method).assert_called_once_with(*expected_args, marker="value")


@pytest.mark.anyio
@pytest.mark.parametrize("method, client_method, argument, path_first, argument_first", ARG_METHODS)
@pytest.mark.parametrize("with_relative_path", (False, True))
async def test_async_argument_delegation(
    mocker: Any,
    method: str,
    client_method: str,
    argument: Any,
    path_first: bool,
    argument_first: bool,
    with_relative_path: bool,
) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client)
    getattr(client, client_method).return_value = SENTINEL

    if with_relative_path:
        if argument_first:
            result = await getattr(obj, method)(argument, "child", marker="value")
        else:
            result = await getattr(obj, method)("child", argument, marker="value")
        expected_path = "/folder/child"
    else:
        result = await getattr(obj, method)(argument, marker="value")
        expected_path = "/folder"

    assert result is SENTINEL
    expected_args = (expected_path, argument) if path_first else (argument, expected_path)
    getattr(client, client_method).assert_called_once_with(*expected_args, marker="value")


def test_sync_listdir_delegation(mocker: Any) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client)
    client.listdir.return_value = iter([SENTINEL])

    result = list(obj.listdir("child", marker="value"))

    assert result == [SENTINEL]
    client.listdir.assert_called_once_with("/folder/child", marker="value")


@pytest.mark.anyio
async def test_async_listdir_delegation(mocker: Any) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client)
    client.listdir.return_value = async_gen([SENTINEL])

    result = [item async for item in obj.listdir("child", marker="value")]

    assert result == [SENTINEL]
    client.listdir.assert_called_once_with("/folder/child", marker="value")


def test_sync_trash_listdir_delegation(mocker: Any) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_trash_resource(client)
    client.trash_listdir.return_value = iter([SENTINEL])

    result = list(obj.listdir("child", marker="value"))

    assert result == [SENTINEL]
    client.trash_listdir.assert_called_once_with("/trash/folder/child", marker="value")


@pytest.mark.anyio
async def test_async_trash_listdir_delegation(mocker: Any) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_trash_resource(client)
    client.trash_listdir.return_value = async_gen([SENTINEL])

    result = [item async for item in obj.listdir("child", marker="value")]

    assert result == [SENTINEL]
    client.trash_listdir.assert_called_once_with("/trash/folder/child", marker="value")


@pytest.mark.parametrize(
    "args, expected_args",
    (
        ((), ("/trash/folder", None)),
        (("/destination",), ("/trash/folder", "/destination")),
        (("child", "/destination"), ("/trash/folder/child", "/destination")),
    ),
)
def test_sync_restore_delegation(mocker: Any, args: tuple[Any, ...], expected_args: tuple[Any, ...]) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_trash_resource(client)
    client.restore_trash.return_value = SENTINEL

    result = obj.restore(*args, marker="value")

    assert result is SENTINEL
    client.restore_trash.assert_called_once_with(*expected_args, marker="value")


@pytest.mark.anyio
@pytest.mark.parametrize(
    "args, expected_args",
    (
        ((), ("/trash/folder", None)),
        (("/destination",), ("/trash/folder", "/destination")),
        (("child", "/destination"), ("/trash/folder/child", "/destination")),
    ),
)
async def test_async_restore_delegation(
    mocker: Any, args: tuple[Any, ...], expected_args: tuple[Any, ...]
) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_trash_resource(client)
    client.restore_trash.return_value = SENTINEL

    result = await obj.restore(*args, marker="value")

    assert result is SENTINEL
    client.restore_trash.assert_called_once_with(*expected_args, marker="value")


def test_sync_download_uses_file_link(mocker: Any) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client, file="https://example.com/file")

    result = obj.download("/tmp/destination", marker="value")

    client.download_by_link.assert_called_once_with(
        "https://example.com/file", "/tmp/destination", marker="value"
    )
    client.download.assert_not_called()
    assert isinstance(result, SyncResourceLinkObject)
    assert result.path == "disk:/folder"


@pytest.mark.anyio
async def test_async_download_uses_file_link(mocker: Any) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client, file="https://example.com/file")

    result = await obj.download("/tmp/destination", marker="value")

    client.download_by_link.assert_called_once_with(
        "https://example.com/file", "/tmp/destination", marker="value"
    )
    client.download.assert_not_called()
    assert isinstance(result, AsyncResourceLinkObject)
    assert result.path == "disk:/folder"


def test_sync_download_relative_path_ignores_file_link(mocker: Any) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client, file="https://example.com/file")
    client.download.return_value = SENTINEL

    result = obj.download("child", "/tmp/destination", marker="value")

    assert result is SENTINEL
    client.download.assert_called_once_with("/folder/child", "/tmp/destination", marker="value")
    client.download_by_link.assert_not_called()


@pytest.mark.anyio
async def test_async_download_relative_path_ignores_file_link(mocker: Any) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client, file="https://example.com/file")
    client.download.return_value = SENTINEL

    result = await obj.download("child", "/tmp/destination", marker="value")

    assert result is SENTINEL
    client.download.assert_called_once_with("/folder/child", "/tmp/destination", marker="value")
    client.download_by_link.assert_not_called()


# (object method, positional args) for the resource mixin
RESOURCE_METHOD_CALLS = (
    ("get_meta", ("child",)),
    ("get_public_meta", ()),
    ("exists", ("child",)),
    ("get_type", ("child",)),
    ("is_dir", ("child",)),
    ("is_file", ("child",)),
    ("listdir", ("child",)),
    ("public_listdir", ()),
    ("get_upload_link", ("child",)),
    ("get_upload_link_object", ("child",)),
    ("upload", ("file",)),
    ("upload_url", ("https://example.com/file",)),
    ("get_download_link", ("child",)),
    ("download", ("/tmp/destination",)),
    ("patch", ({"custom": "value"},)),
    ("publish", ("child",)),
    ("unpublish", ("child",)),
    ("get_public_settings", ("child",)),
    ("get_public_available_settings", ("child",)),
    ("update_public_settings", ({"read_only": True},)),
    ("mkdir", ("child",)),
    ("makedirs", ("child",)),
    ("remove", ("child",)),
    ("move", ("/destination",)),
    ("rename", ("new-name.txt",)),
    ("copy", ("/destination",)),
)


@pytest.mark.parametrize("method, args", RESOURCE_METHOD_CALLS)
def test_sync_unbound_resource_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_sync_resource(None)

    with pytest.raises(ValueError, match="not bound"):
        getattr(obj, method)(*args)


@pytest.mark.anyio
@pytest.mark.parametrize("method, args", RESOURCE_METHOD_CALLS)
async def test_async_unbound_resource_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_async_resource(None)

    with pytest.raises(ValueError, match="not bound"):
        await invoke_async(obj, method, *args)


# (object method, positional args) for the trash resource classes
TRASH_METHOD_CALLS = (
    ("get_meta", ("child",)),
    ("exists", ("child",)),
    ("get_type", ("child",)),
    ("is_dir", ("child",)),
    ("is_file", ("child",)),
    ("listdir", ("child",)),
    ("remove", ("child",)),
    ("restore", ()),
)


@pytest.mark.parametrize("method, args", TRASH_METHOD_CALLS)
def test_sync_unbound_trash_resource_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_sync_trash_resource(None)

    with pytest.raises(ValueError, match="not bound"):
        getattr(obj, method)(*args)


@pytest.mark.anyio
@pytest.mark.parametrize("method, args", TRASH_METHOD_CALLS)
async def test_async_unbound_trash_resource_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_async_trash_resource(None)

    with pytest.raises(ValueError, match="not bound"):
        await invoke_async(obj, method, *args)


PATH_REQUIRED_RESOURCE_METHOD_CALLS = tuple(
    call for call in RESOURCE_METHOD_CALLS if call[0] not in {name for name, _ in PUBLIC_METHODS}
)


@pytest.mark.parametrize("method, args", PATH_REQUIRED_RESOURCE_METHOD_CALLS)
def test_sync_missing_path_raises(mocker: Any, method: str, args: tuple[Any, ...]) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client, path=None)

    with pytest.raises(ValueError, match="doesn't have a path"):
        getattr(obj, method)(*args)


@pytest.mark.anyio
@pytest.mark.parametrize("method, args", PATH_REQUIRED_RESOURCE_METHOD_CALLS)
async def test_async_missing_path_raises(mocker: Any, method: str, args: tuple[Any, ...]) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client, path=None)

    with pytest.raises(ValueError, match="doesn't have a path"):
        await invoke_async(obj, method, *args)


@pytest.mark.parametrize("method, args", TRASH_METHOD_CALLS)
def test_sync_missing_trash_path_raises(mocker: Any, method: str, args: tuple[Any, ...]) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_trash_resource(client, path=None)

    with pytest.raises(ValueError, match="doesn't have a path"):
        getattr(obj, method)(*args)


@pytest.mark.anyio
@pytest.mark.parametrize("method, args", TRASH_METHOD_CALLS)
async def test_async_missing_trash_path_raises(mocker: Any, method: str, args: tuple[Any, ...]) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_trash_resource(client, path=None)

    with pytest.raises(ValueError, match="doesn't have a path"):
        await invoke_async(obj, method, *args)


@pytest.mark.parametrize("method", ("get_public_meta", "public_listdir"))
def test_sync_public_missing_key_raises(mocker: Any, method: str) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = make_sync_resource(client)

    with pytest.raises(ValueError, match="public_key/public_url"):
        getattr(obj, method)()


@pytest.mark.anyio
@pytest.mark.parametrize("method", ("get_public_meta", "public_listdir"))
async def test_async_public_missing_key_raises(mocker: Any, method: str) -> None:
    client = mocker.AsyncMock(spec=yadisk.AsyncClient)
    obj = make_async_resource(client)

    with pytest.raises(ValueError, match="public_key/public_url"):
        await invoke_async(obj, method)


BAD_ARITY_CALLS = (
    ("download", ()),
    ("download", ("a", "b", "c")),
    ("patch", ()),
    ("patch", ("a", "b", "c")),
    ("update_public_settings", ()),
    ("update_public_settings", ("a", "b", "c")),
    ("move", ()),
    ("move", ("a", "b", "c")),
    ("rename", ()),
    ("rename", ("a", "b", "c")),
    ("copy", ()),
    ("copy", ("a", "b", "c")),
)


@pytest.mark.parametrize("method, args", BAD_ARITY_CALLS)
def test_sync_bad_arity_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_sync_resource(object())

    with pytest.raises(TypeError):
        getattr(obj, method)(*args)


@pytest.mark.anyio
@pytest.mark.parametrize("method, args", BAD_ARITY_CALLS)
async def test_async_bad_arity_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_async_resource(object())

    with pytest.raises(TypeError):
        await invoke_async(obj, method, *args)


TRASH_BAD_ARITY_CALLS = (
    ("restore", ("a", "b", "c")),
    ("restore", ("a", "b", "c", "d")),
)


@pytest.mark.parametrize("method, args", TRASH_BAD_ARITY_CALLS)
def test_sync_trash_bad_arity_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_sync_trash_resource(object())

    with pytest.raises(TypeError):
        getattr(obj, method)(*args)


@pytest.mark.anyio
@pytest.mark.parametrize("method, args", TRASH_BAD_ARITY_CALLS)
async def test_async_trash_bad_arity_raises(method: str, args: tuple[Any, ...]) -> None:
    obj = make_async_trash_resource(object())

    with pytest.raises(TypeError):
        await invoke_async(obj, method, *args)


def test_sync_resource_link_uses_link_path(mocker: Any) -> None:
    client = mocker.MagicMock(spec=yadisk.Client)
    obj = SyncResourceLinkObject.from_path("/folder", yadisk=client)

    obj.get_meta("child")

    client.get_meta.assert_called_once_with("disk:/folder/child")
