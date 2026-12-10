# -*- coding: utf-8 -*-

from functools import partial

import pytest

from yadisk._common import int_or_error, str_or_error
from yadisk.objects import YaDiskObject


class ExampleObject(YaDiskObject):
    def __init__(self, data=None, client=None):
        super().__init__(
            {"name": str_or_error,
             "count": int_or_error,
             "child": partial(ExampleObject, client=client)},
            client)
        self.set_alias("title", "name")
        self.import_fields(data)


def test_attribute_and_subscript_access():
    obj = ExampleObject({"name": "foo"})

    assert obj.name == obj["name"] == "foo"

    obj.count = 1
    assert obj["count"] == 1

    obj["count"] = 2
    assert obj.count == 2


def test_alias_maps_to_field():
    obj = ExampleObject({"title": "foo"})

    assert obj.title == obj["title"] == "foo"

    obj.title = "bar"
    assert obj.name == "bar"

    del obj["title"]
    assert obj.name is None


def test_unset_fields_are_none():
    obj = ExampleObject()

    assert obj.name is None
    assert obj["name"] is None
    assert obj.field is not None  # the method itself is not a field


def test_import_fields_ignores_unknown_keys():
    obj = ExampleObject({"name": "foo", "unknown": 1})

    assert obj.name == "foo"
    assert obj.count is None
    assert "unknown" not in dir(obj)


def test_type_validation():
    obj = ExampleObject()

    with pytest.raises(ValueError):
        obj.name = 1

    with pytest.raises(ValueError):
        obj["count"] = "1"

    with pytest.raises(ValueError):
        ExampleObject({"count": "1"})


def test_unknown_field_access():
    obj = ExampleObject()

    with pytest.raises(AttributeError):
        _ = obj.unknown

    with pytest.raises(AttributeError):
        obj.unknown = 1

    with pytest.raises(KeyError):
        obj["unknown"]

    with pytest.raises(KeyError):
        del obj["unknown"]


def test_unknown_subscript_assignment_raises_key_error():
    with pytest.raises(KeyError):
        ExampleObject()["unknown"] = 1


def test_field_and_matmul():
    obj = ExampleObject({"name": "foo"})

    assert obj.field("name") == obj @ "name" == "foo"
    assert obj.field("title") == "foo"

    with pytest.raises(ValueError):
        _ = obj.field("count")

    with pytest.raises(ValueError):
        _ = obj @ "count"


def test_delete_keeps_field_declared():
    obj = ExampleObject({"name": "foo"})

    del obj["name"]

    assert obj.name is None
    assert "name" in dir(obj)


def test_mutation_helpers():
    obj = ExampleObject({"name": "foo"})

    obj.set_field_type("extra", str_or_error)
    obj["extra"] = "bar"
    assert obj.extra == "bar"

    obj.set_alias("other", "count")
    obj.other = 1
    assert obj.count == 1

    obj.remove_alias("other")
    with pytest.raises(AttributeError):
        _ = obj.other

    obj.remove_field("name")
    with pytest.raises(AttributeError):
        _ = obj.name


def test_container_protocols():
    obj = ExampleObject({"name": "foo"})

    assert len(obj) == 1
    assert list(obj) == ["name"]
    assert {"name", "count", "title"} <= set(dir(obj))


def test_nested_object_inherits_client():
    client = object()
    obj = ExampleObject({"child": {"name": "foo"}}, client)

    assert obj.child._yadisk is client
