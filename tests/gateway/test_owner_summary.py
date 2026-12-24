"""主人汇总条五数只读聚合（GET /v1/owner-summary）回归。

口径：待审批走 approvals.pending_approval_count 唯一口径（含
Space 门）；失败/在跑/昨夜完成走任务台账 list_tasks total
（owners 子树 + visible_space_ids 本人 membership）；未读走
a2a.list_notices only_unacked。昨夜完成 = completed 且
completed_at 在 [now-86400, now]。
负测：跨 Space 计数不泄漏、他人数据不计、无权限 401、空数据
真实 0、数据源故障 null 不装 0。
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

NOW = 1_800_000_000.0
BOSS = "boss"
OTHER = "other"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
        "JARVIS_WORKFLOW_DB": str(tmp_path / "workflow.db"),
        "JARVIS_A2A_STATE_FILE": str(tmp_path / "a2a_state.json"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    import src.company_space.store as space_store_module
    import src.workflow.store as workflow_store_module

    workflow_store_module.reset_workflow_stores()
    space_store_module._reset_company_space_store()
    yield values
    workflow_store_module.reset_workflow_stores()
    space_store_module._reset_company_space_store()


@pytest.fixture()
def ledger(tmp_path):
    from src.gateway.task_ledger import TaskLedger

    store = TaskLedger(str(tmp_path / "ledger.db"))
    yield store
    store.close()


def _viewer(principal=BOSS, *, is_root=False, subtree=None):
    from src.gateway.ai_management import GoalViewer

    return GoalViewer(
        principal=principal,
        subtree=tuple(subtree or (principal,)),
        is_root=is_root,
        standalone=False,
    )


def _seed_task(ledger, task_id, status, *, owner=BOSS, space_id=None,
               updated_at=NOW):
    return ledger.sync_view_task(
        task_id=task_id, title=task_id, owner_account_id=owner,
        space_id=space_id, status=status, source="manual",
        created_at=updated_at - 60, updated_at=updated_at)


def _seed_approval(owner=BOSS, space_id=""):
    from src.workflow.store import get_workflow_store

    return get_workflow_store().create_approval(
        run_id="", step_id="", node_id="", def_id="",
        title="待批", operation="op", reason="r",
        approvers=[owner], submitted_by=owner,
        owner_account_id=owner, timeout_seconds=3600,
        space_id=space_id)


def test_empty_data_returns_real_zeros(env, ledger):
    from src.gateway.owner_summary import owner_summary

    result = owner_summary(_viewer(), now=NOW, ledger=ledger)
    assert result["available"] is True
    assert result["counts"] == {
        "pending_approvals": 0,
        "failed_tasks": 0,
        "running_tasks": 0,
        "completed_last_24h": 0,
        "unread_notifications": 0,
    }
    assert result["window"]["completed_since"] == NOW - 86400
    assert result["window"]["completed_until"] == NOW
    assert set(result["definitions"]) == set(result["counts"])


def test_five_counts_and_cross_space_isolation(env, ledger):
    from src.gateway.a2a import ack_notice, push_notice
    from src.gateway.owner_summary import owner_summary

    _seed_approval()
    _seed_approval()
    _seed_approval(owner=OTHER)                 # 他人不计
    _seed_approval(space_id="space-b")          # 跨 Space 不泄漏

    _seed_task(ledger, "t-failed", "failed")
    _seed_task(ledger, "t-running", "running")
    _seed_task(ledger, "t-done-recent", "completed",
               updated_at=NOW - 3600)
    _seed_task(ledger, "t-done-old", "completed",
               updated_at=NOW - 90000)          # 超 24h 不计
    _seed_task(ledger, "t-done-future", "completed",
               updated_at=NOW + 3600)           # 未来不计
    _seed_task(ledger, "t-failed-other", "failed", owner=OTHER)
    _seed_task(ledger, "t-failed-space-b", "failed",
               space_id="space-b")              # 跨 Space 不泄漏

    push_notice("done", "一", "b", owner=BOSS)
    acked = push_notice("done", "二", "b", owner=BOSS)
    ack_notice(acked["id"])
    push_notice("stuck", "三", "b", owner=BOSS)
    push_notice("done", "四", "b", owner=OTHER)  # 他人不计

    result = owner_summary(_viewer(), now=NOW, ledger=ledger)
    assert result["counts"] == {
        "pending_approvals": 2,
        "failed_tasks": 1,
        "running_tasks": 1,
        "completed_last_24h": 1,
        "unread_notifications": 2,
    }

    # root 不限 Space 域：space-b 的待批与失败进入计数（同子树内）。
    root_result = owner_summary(
        _viewer(is_root=True), now=NOW, ledger=ledger)
    assert root_result["counts"]["pending_approvals"] == 3
    assert root_result["counts"]["failed_tasks"] == 2


def test_completed_window_boundary_and_null(env, ledger):
    _seed_task(ledger, "t-edge", "completed", updated_at=NOW - 86400)
    _seed_task(ledger, "t-before", "completed",
               updated_at=NOW - 86401)
    _seed_task(ledger, "t-null", "completed", updated_at=NOW - 60)
    import sqlite3

    conn = sqlite3.connect(ledger._db_path)
    conn.execute(
        "UPDATE tasks SET completed_at=NULL WHERE task_id='t-null'")
    conn.commit()
    conn.close()

    result = ledger.list_tasks(
        status="completed", owners=[BOSS],
        completed_since=NOW - 86400, completed_until=NOW, limit=1)
    assert result["total"] == 1  # 只有恰在窗左界的一条


def test_source_failure_is_null_not_zero(env):
    from src.gateway.owner_summary import owner_summary

    class BrokenLedger:
        def list_tasks(self, **kwargs):
            raise RuntimeError("ledger down")

    result = owner_summary(_viewer(), now=NOW, ledger=BrokenLedger())
    assert result["available"] is False
    assert result["counts"]["failed_tasks"] is None
    assert result["counts"]["running_tasks"] is None
    assert result["counts"]["completed_last_24h"] is None
    assert result["sources"]["failed_tasks"]["available"] is False
    # 其余数据源不受影响，仍是真实数字。
    assert result["counts"]["pending_approvals"] == 0
    assert result["counts"]["unread_notifications"] == 0


def test_route_shape_and_unauthorized(env, tmp_path, monkeypatch):
    import src.gateway.owner_summary as owner_summary_module
    from src.gateway.task_ledger import reset_task_ledger_instances

    monkeypatch.setenv(
        "JARVIS_TASK_LEDGER_DB", str(tmp_path / "route-ledger.db"))
    reset_task_ledger_instances()
    try:
        app = FastAPI()
        app.include_router(
            owner_summary_module.build_router(lambda: _viewer()))
        with TestClient(app) as client:
            response = client.get("/v1/owner-summary")
        assert response.status_code == 200, response.text
        body = response.json()
        assert set(body["counts"]) == {
            "pending_approvals", "failed_tasks", "running_tasks",
            "completed_last_24h", "unread_notifications"}
        assert body["available"] is True
        assert all(value == 0 for value in body["counts"].values())
    finally:
        reset_task_ledger_instances()

    def _deny():
        raise HTTPException(status_code=401, detail="unauthorized")

    denied_app = FastAPI()
    denied_app.include_router(
        owner_summary_module.build_router(_deny))
    with TestClient(denied_app) as client:
        assert client.get("/v1/owner-summary").status_code == 401


def test_main_mounts_owner_summary_with_human_gate():
    main_py = (
        Path(__file__).resolve().parents[2]
        / "src" / "gateway" / "main.py").read_text(encoding="utf-8")
    assert "_build_owner_summary_router(_workflow_viewer)" in main_py
    mount = main_py.split("_build_owner_summary_router(_workflow_viewer)")[1]
    assert "_require_human" in mount.split(")", 2)[0] + mount[:200]
