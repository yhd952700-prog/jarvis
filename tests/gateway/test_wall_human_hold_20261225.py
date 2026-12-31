"""墙 sync human_hold 守卫（2026-12-25，残留 A 片登记项收口）。

缺陷：人工接管（human_hold=1）过的空间任务墙任务，下次打开空间
GET 全量补同步（_sync_space_wall -> sync_view_task source=space_wall）
把台账状态/负责人/归属覆回墙面旧值，接管被静默撤销。

口径：human_hold 期间墙 sync 以台账为准——状态/负责人/owner/
space/source/completed_at 不覆回；标题等非状态归属字段仍同步。
非 hold 任务墙 sync 行为不变；hold 解除后墙 sync 恢复生效。
"""
from __future__ import annotations

from src.gateway.task_ledger import TaskLedger


def _wall_sync(ledger, **over):
    kw = dict(
        task_id="wall-1", title="墙任务", owner_account_id="alice",
        space_id="space-1", assignee_type="human", assignee_id="bob",
        assignee_name="bob", status="todo", source="space_wall")
    kw.update(over)
    return ledger.sync_view_task(**kw)


def test_wall_sync_does_not_override_human_hold(tmp_path):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    _wall_sync(ledger)
    taken = ledger.takeover("wall-1", principal="carol", reason="接管")
    assert taken["status"] == "pending"
    assert taken["human_hold"] is True
    # 打开空间全量补同步：墙面仍是旧状态/旧负责人，且归属字段漂移
    after = _wall_sync(
        ledger, title="墙任务（改名）", owner_account_id="mallory",
        space_id="space-2", assignee_id="bob", assignee_name="bob",
        status="done")
    assert after["status"] == "pending"
    assert after["assignee"] == {
        "type": "human", "id": "carol", "name": "carol"}
    assert after["owner_account_id"] == "alice"
    assert after["space_id"] == "space-1"
    assert after["source"] == "space_wall"
    assert after["human_hold"] is True
    assert after["completed_at_epoch"] is None
    # 非状态/归属字段仍同步，不因守卫冻结整行
    assert after["title"] == "墙任务（改名）"


def test_wall_sync_still_updates_without_hold(tmp_path):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    _wall_sync(ledger)
    after = _wall_sync(
        ledger, assignee_id="dave", assignee_name="dave", status="done")
    assert after["status"] == "completed"
    assert after["assignee"]["id"] == "dave"
    assert after["completed_at_epoch"] is not None


def test_wall_sync_applies_again_after_hold_cleared(tmp_path):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    _wall_sync(ledger)
    ledger.takeover("wall-1", principal="carol")
    blocked = _wall_sync(ledger, status="done")
    assert blocked["status"] == "pending"
    ledger.clear_human_hold("wall-1")
    after = _wall_sync(ledger, status="done")
    assert after["status"] == "completed"
    assert after["assignee"]["id"] == "bob"
