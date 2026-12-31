"""adapter-check 20261227 守卫：ClickUp 适配器本体判定。

登记 docs/ADAPTER-CHECK-20261227.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
requests_toolbelt 本机缺失时 stub（multipart 本体另有守卫，
正式包随包锁）。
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
    ConnectionStatus, IntegrationConfig, IntegrationError,
)
from src.integrations.clickup_adapter import (
    ClickUpAdapter, ClickUpTaskPriority,
)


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


def test_parse_task_garbage_never_crashes_or_rides():
    ad, _ = _adapter()
    task = ad._parse_task({
        "id": ["x"], "name": {"secret": "S"}, "status": "open",
        "list": "l", "priority": {"id": True}, "tags": "urgent",
        "due_date": "false", "assignees": [{"token": "SECRET"}],
        "creator": "bob", "time_estimate": "false",
    })
    assert task.id == "" and task.name == "" and task.status == ""
    assert task.priority is None and task.tags == []
    assert task.due_date is None and task.creator_id == 0
    assert task.time_estimate == 0
    assert "SECRET" not in repr(task.extra)
    assert "SECRET" not in repr(task.assignees)
    ok = ad._parse_task({
        "id": "86a", "name": "Ship", "status": {"status": "open"},
        "priority": {"id": "2"}, "tags": [{"name": "urgent"}, "bad"],
        "due_date": "1730000000000",
    })
    assert ok.priority is ClickUpTaskPriority.HIGH
    assert ok.tags == ["urgent"] and ok.due_date == 1730000000000


def test_connect_no_fake_connected():
    ad, _ = _adapter(ret={})
    with pytest.raises(IntegrationError):
        ad.connect()
    assert ad._status is not ConnectionStatus.CONNECTED
    ad2, _ = _adapter(ret={"user": "bob", "teams": "t"})
    with pytest.raises(IntegrationError):
        ad2.connect()
    ad3, _ = _adapter(ret={
        "user": {"id": 7, "username": {"secret": "S"}},
        "teams": [{"id": "team1"}]})
    assert ad3.connect() is True
    assert ad3._user_id == 7 and ad3._username == ""
    assert ad3._workspace_id == "team1"


def test_create_task_write_shapes_fail_closed():
    ad, calls = _adapter(ret={"id": "9", "name": "real"})
    for kwargs in (
        dict(assignees="bob"), dict(tags=[{"x": 1}]), dict(due_date=True),
        dict(priority="high"), dict(name=""), dict(list_id=["l"]),
        dict(approval_id="SECRET", **{"priority": "high"}),
    ):
        kw = dict(kwargs)
        name = kw.pop("name", "real")
        list_id = kw.pop("list_id", "l1")
        with pytest.raises((ValueError, TypeError)):
            ad.create_task(list_id, name, **kw)
    assert calls == []
    task = ad.create_task(
        "l1", "real", assignees=[7], tags=["urgent"],
        priority=ClickUpTaskPriority.HIGH, approval_id="SECRET")
    assert task.id == "9"
    payload = calls[0][2]
    assert payload["assignees"] == [7] and payload["priority"] == 2
    assert "approval_id" not in payload and "SECRET" not in repr(payload)


def test_list_tasks_params_and_rows_judged():
    ad, calls = _adapter(ret={
        "tasks": [{"id": "1"}, "bad", {"id": ["x"]}],
        "last_page": "false", "page": {"s": 1}})
    out = ad.list_tasks("l1", statuses="open")
    assert [t.id for t in out["tasks"]] == ["1", ""]
    assert out["last_page"] is False and out["page"] == 0
    assert calls[0][1]["statuses[0]"] == "open"
    assert "statuses[1]" not in calls[0][1]
    for kwargs in (dict(page=-1), dict(page=True),
                   dict(order_by={"x": 1}), dict(archived="false"),
                   dict(statuses=[{"x": 1}])):
        with pytest.raises((ValueError, TypeError)):
            ad.list_tasks("l1", **kwargs)


def test_delete_and_time_entry_judged():
    ad, calls = _adapter(ret={"data": {"id": "e1"}})
    with pytest.raises((ValueError, TypeError)):
        ad.delete_task(["x"])
    with pytest.raises((ValueError, TypeError)):
        ad.create_time_entry("w", "t", 200, 100)
    with pytest.raises((ValueError, TypeError)):
        ad.create_time_entry("w", "t", True, 100)
    assert calls == []
    entry = ad.create_time_entry("w", "t", 100, 200, billable=True)
    assert entry.id == "e1" and calls[0][2]["duration"] == 100


def test_other_entities_garbage_cleaned():
    ad, _ = _adapter(ret={"comments": [{"id": "c", "user": "bob"}]})
    comments = ad.list_comments("t1")
    assert comments[0].user_id == 0 and comments[0].user_name == ""
    ad2, _ = _adapter(ret={"teams": "abc"})
    assert ad2.list_workspaces() == []
    space = ad._parse_space({"id": "s", "admin": "false",
                              "archived": "false"})
    assert space.admin is False and space.archived is False
    folder = ad._parse_folder({"id": "f", "lists": "abc"})
    assert folder.lists == []
    ad3, _ = _adapter(ret={"fields": [{
        "id": "f", "required": "false", "date_created": "false"}]})
    fields = ad3.list_custom_fields("l1")
    assert fields[0].required is False
    assert fields[0].date_created is None
    ad4, _ = _adapter(ret={"checklist": "x"})
    with pytest.raises((ValueError, TypeError)):
        ad4.create_checklist("t1", {"name": 1})


def test_attachment_shapes_fail_closed():
    ad, _ = _adapter()
    for filename, data in (({"f": 1}, b"x"), ("a/b.txt", b"x"),
                           ("a.txt", "notbytes"), ("a.txt", b"")):
        with pytest.raises((ValueError, TypeError)):
            ad.create_attachment("t1", filename, data)
