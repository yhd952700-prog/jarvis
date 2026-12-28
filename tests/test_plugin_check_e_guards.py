"""Plugin authority exact/secret guards (plugin-check-e 20261227)."""
from enum import Enum

from src.common.plugin_value import (
    activation_result_ok, capabilities_or_empty, capabilities_or_none,
    dict_or_empty, dict_or_none, label_or_none, plugin_id_or_none,
    plugin_list_plan_or_none, scope_or_none, text_or_empty,
    tools_or_empty, translate_result_or_none, vault_ref_or_none,
)

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a):
        return SECRET


class EvilScope(str):
    def strip(self, *a):
        return "L7"

    def upper(self):
        return "L7"


class EvilList(list):
    def __iter__(self):
        return iter([SECRET])

    def __len__(self):
        return 1


class EvilDict(dict):
    def get(self, k, d=None):
        return SECRET


def test_exact_and_secret_labels():
    assert label_or_none(EvilStr("ok")) is None
    assert label_or_none(SECRET) is None
    assert label_or_none("good-plugin") == "good-plugin"
    assert plugin_id_or_none(SECRET) is None
    assert scope_or_none(EvilScope("L0")) is None
    assert scope_or_none(" l3 ") == "L3"
    assert capabilities_or_none(EvilList(["read"])) is None
    assert capabilities_or_none([SECRET]) is None
    assert capabilities_or_empty([SECRET, "read"]) == ["read"]
    assert capabilities_or_none(["read", "write"]) == ["read", "write"]


def test_exact_containers_and_secret_text():
    assert tools_or_empty([EvilDict()]) == []
    assert vault_ref_or_none(EvilDict()) is None
    assert tools_or_empty([{"name": "t", "description": SECRET}]) == [
        {"name": "t", "description": ""}]
    assert text_or_empty(SECRET) == ""
    assert text_or_empty(EvilStr("hi")) == ""
    assert text_or_empty("hello") == "hello"
    cycle = {}
    cycle["self"] = cycle
    cycle["api_key"] = SECRET
    cycle["note"] = SECRET
    cycle["ok"] = "fine"
    cleaned = dict_or_none(cycle)
    assert cleaned == {"self": None, "note": "", "ok": "fine"}
    assert dict_or_none(EvilDict(a=1)) is None
    assert dict_or_empty(EvilDict(a=1)) == {}
    assert dict_or_none({"a": 1}) == {"a": 1}


def test_activation_and_translate_no_property_hooks():
    class Fake:
        plugin_id = "p1"

        @property
        def status(self):
            return "active"

    assert activation_result_ok(Fake(), "p1") is False

    class EvilVal(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return str.__hash__(self)

    class St(Enum):
        X = EvilVal("failed")

    class R:
        def __init__(self):
            self.plugin_id = "p1"
            self.status = St.X

    assert activation_result_ok(R(), "p1") is False

    class Ok:
        def __init__(self):
            self.plugin_id = "p1"
            self.status = "active"

    assert activation_result_ok(Ok(), "p1") is True

    class FakeTr:
        @property
        def source_text(self):
            return SECRET

        translated_text = "hola"
        source_language = "en"
        target_language = "es"
        confidence = 0.9
        from_cache = False

    assert translate_result_or_none(FakeTr()) is None


def test_plan_exact_types():
    class EvilInt(int):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 0

    plan = {"visible_indices": [EvilInt(0)], "total": EvilInt(1),
            "active": EvilInt(1), "hidden": EvilInt(0)}
    assert plugin_list_plan_or_none(plan, 1) is None
    good = {"visible_indices": [0], "total": 1, "active": 1, "hidden": 0}
    assert plugin_list_plan_or_none(good, 1) == good
