"""clickup-check 20261227 守卫：ClickUp 适配残留面判定。

登记 docs/CLICKUP-CHECK-20261227.md。adapter-check 20261227
已判定本体未重做；本批：假值垃圾静默丢弃、features 非 dict
照发、空 id 假成功、缓存篡改写后崩、状态篡改骑行、自定义
字段值列表 secret 未清。离线 mock _api_call，不发真请求。
"""
import sys
import types

try:
    import importlib

    importlib.import_module("requests_toolbelt")
except ImportError:
    _m = types.ModuleType("requests_toolbelt")
    _m.MultipartEncoder = object
    sys.modules["requests_toolbelt"] = _m

import pytest

from src.integrations.base_adapter import (
    IntegrationConfig, IntegrationError,
)
from src.integrations.clickup_adapter import ClickUpAdapter


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    ad = ClickUpAdapter(IntegrationConfig(
        name="clickup", base_url="", api_key="pk_test"))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_falsy_garbage_never_silently_dropped():
    ad, calls = _adapter(ret={"id": "1", "data": []})
    for fn in (
        lambda: ad.create_task("l", "n", description=[]),
        lambda: ad.create_task("l", "n", description=0),
        lambda: ad.create_task("l", "n", status=[]),
        lambda: ad.create_task("l", "n", status=0),
        lambda: ad.update_task("t", description=0),
        lambda: ad.create_list("f", "n", content=[]),
        lambda: ad.create_space("w", "n", features=[]),
        lambda: ad.create_space("w", "n", features="x"),
        lambda: ad.create_space("w", "n", features=123),
        lambda: ad.create_checklist_item("t", "c", "n", parent=[]),
        lambda: ad.get_time_entries("w", task_id=[]),
        lambda: ad.list_comments("t", start_id=[]),
        lambda: ad.create_time_entry(
            "w", "t", 1, 2, description=[]),
    ):
        with pytest.raises((ValueError, TypeError)):
            fn()
    assert calls == []
    # 真空值仍照常省略/清空，不误伤
    task = ad.create_task("l", "n", description="", status="")
    assert task.id == "1"
    assert "description" not in calls[-1][2]
    space = ad.create_space("w", "n", features={"due_dates": True})
    assert space.id == "1"
    assert calls[-1][2]["features"] == {"due_dates": True}


def test_empty_id_response_never_fake_success():
    ad, _ = _adapter(ret={})
    for fn in (
        lambda: ad.create_task("l", "n"),
        lambda: ad.get_task("t"),
        lambda: ad.update_task("t", name="n"),
        lambda: ad.create_list("f", "n"),
        lambda: ad.get_list("l"),
        lambda: ad.create_folder("s", "n"),
        lambda: ad.get_folder("f"),
        lambda: ad.create_space("w", "n"),
        lambda: ad.get_space("s"),
        lambda: ad.create_comment("t", "hi"),
        lambda: ad.create_checklist("t", "n"),
        lambda: ad.create_time_entry("w", "t", 1, 2),
    ):
        with pytest.raises(IntegrationError):
            fn()
    ad2, _ = _adapter(ret={"id": ["x"]})
    with pytest.raises(IntegrationError):
        ad2.create_task("l", "n")


def test_tampered_cache_never_crashes_after_write():
    ad, calls = _adapter(ret={"id": "1"})
    ad._cached_tasks = []
    assert ad.create_task("l", "n").id == "1"
    assert len(calls) == 1
    ad._cached_tasks = "x"
    assert ad.get_task("t").id == "1"
    ad2, _ = _adapter(ret={"id": "2", "tasks": [{"id": "3"}]})
    ad2._cached_lists = "x"
    assert ad2.create_list("f", "n").id == "2"
    ad2._cached_tasks = None
    assert ad2.list_tasks("l")["tasks"][0].id == "3"
    assert ad2.get_status().extra["cached_tasks"] == 0


def test_tampered_status_fields_never_ride():
    ad, _ = _adapter()
    ad._username = {"note": "SECRET"}
    ad._user_id = {"note": "SECRET"}
    ad._workspace_id = ["SECRET"]
    extra = ad.get_status().extra
    assert "SECRET" not in repr(extra)
    assert extra["username"] == "" and extra["user_id"] == 0
    assert extra["workspace_id"] == ""
    ad._username = "bob"
    ad._user_id = 7
    ad._workspace_id = "team1"
    extra = ad.get_status().extra
    assert extra["username"] == "bob" and extra["user_id"] == 7
    assert extra["workspace_id"] == "team1"


def test_custom_field_value_secret_cleaned_any_shape():
    ad, calls = _adapter(ret={})
    assert ad.set_custom_field_value(
        "t", "f", [{"api_key": "SECRET", "ok": 1}]) is True
    assert "SECRET" not in repr(calls[-1][2])
    assert calls[-1][2]["value"] == [{"ok": 1}]
    assert ad.set_custom_field_value("t", "f", "plain") is True
    assert calls[-1][2]["value"] == "plain"
    with pytest.raises((ValueError, TypeError)):
        ad.set_custom_field_value("t", "f", float("nan"))
