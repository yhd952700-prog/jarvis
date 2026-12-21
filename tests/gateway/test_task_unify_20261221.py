"""任务合一（Hughes 2026-12-21 组8）：一套台账唯一权威。

空间任务墙 / 团队小队 / 定时运行 / POST /v1/tasks 都是同一台账
的不同视图：旧编号原样保留、状态七态同口径、跨 Space 隔离。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.gateway.task_ledger import TaskLedger, reset_task_ledger_instances


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "ledger.db"))
    import src.kernels.identity as ident
    monkeypatch.setattr(ident, "_global_manager", None)
    from src.company_space import _reset_company_space_store
    from src.spaces import store as legacy_store
    _reset_company_space_store()
    legacy_store._space_store = None
    reset_task_ledger_instances()
    yield
    reset_task_ledger_instances()
    _reset_company_space_store()
    legacy_store._space_store = None


def _headers(subject: str) -> dict:
    from src.security import get_jwt_handler
    token, _ = get_jwt_handler().create_token(
        subject=subject, metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


def _make_tree():
    from src.kernels.identity import get_identity_manager
    m = get_identity_manager()
    m.register_root_account("boss")
    m.create_member_account(actor="boss", principal="alice")
    m.create_member_account(actor="boss", principal="bob")


def test_space_wall_task_visible_in_ledger_and_isolated():
    _make_tree()
    with TestClient(get_app()) as c:
        h = _headers("boss")
        sp = c.post("/v1/spaces", json={"name": "甲空间"},
                    headers=h).json()["space"]
        r = c.post(f"/v1/spaces/{sp['space_id']}/tasks",
                   json={"title": "空间派的活"}, headers=h)
        assert r.status_code == 201, r.text
        item = r.json()["task"]
        # 台账全量列表可见，旧编号原样、归属 Space 正确
        listing = c.get("/v1/tasks", headers=h).json()
        mine = [t for t in listing["items"]
                if t["task_id"] == item["item_id"]]
        assert len(mine) == 1
        assert mine[0]["source"] == "space_wall"
        assert mine[0]["space_id"] == sp["space_id"]
        assert mine[0]["status"] == "pending_assignment"
        # 状态流转三面同状态：墙改 done -> 台账 completed + 成果面
        c.patch(f"/v1/spaces/{sp['space_id']}/tasks/{item['item_id']}",
                json={"status": "done"}, headers=h)
        detail = c.get(f"/v1/tasks/{item['item_id']}", headers=h).json()
        assert detail["status"] == "completed"
        # 隔离负测：非成员 bob 查不到该 Space 的任务
        hb = _headers("bob")
        assert c.get(f"/v1/tasks/{item['item_id']}",
                     headers=hb).status_code == 404
        bl = c.get("/v1/tasks", headers=hb).json()
        assert all(t["task_id"] != item["item_id"] for t in bl["items"])
        # 删除同步
        c.delete(f"/v1/spaces/{sp['space_id']}/tasks/{item['item_id']}",
                 headers=h)
        assert c.get(f"/v1/tasks/{item['item_id']}",
                     headers=h).status_code == 404


def test_post_tasks_create_unified_entry():
    _make_tree()
    with TestClient(get_app()) as c:
        h = _headers("boss")
        r = c.post("/v1/tasks", json={"title": "直接派的活"}, headers=h)
        assert r.status_code == 201, r.text
        task = r.json()["task"]
        assert task["source"] == "manual"
        listing = c.get("/v1/tasks", headers=h).json()
        assert any(t["task_id"] == task["task_id"]
                   for t in listing["items"])
        # 伪造 Space 中性 404（非 root）
        ha = _headers("alice")
        r = c.post("/v1/tasks",
                   json={"title": "x", "space_id": "sp-nope"}, headers=ha)
        assert r.status_code == 404


def test_team_and_routine_views_sync_to_ledger(tmp_path):
    ledger = TaskLedger(str(tmp_path / "ledger.db"))
    from src.gateway.team import _sync_team_task_to_ledger
    _sync_team_task_to_ledger({
        "task_id": "team-abc", "title": "小队活", "status": "done",
        "created_by": "boss", "created_at": 1.0, "updated_at": 2.0,
        "subtasks": [{"kind": "files", "title": "整理", "status": "done",
                      "detail": "匹配 3 个文件"}]})
    task = ledger.get_task("team-abc")
    assert task["status"] == "completed" and task["source"] == "team"
    assert task["artifacts"][0]["detail"] == "匹配 3 个文件"
    # 幂等：重复同步不重复建
    _sync_team_task_to_ledger({
        "task_id": "team-abc", "title": "小队活", "status": "done",
        "created_by": "boss", "created_at": 1.0, "updated_at": 3.0,
        "subtasks": []})
    assert ledger.list_tasks(limit=50)["total"] == 1

    from src.tasks.routines import RoutineStore
    store = RoutineStore(str(tmp_path / "routines.db"))
    routine = store.create_routine(
        name="晨报", owner_account_id="boss", created_by="boss",
        trigger_type="schedule", schedule="0 8 * * *",
        timezone_name="Asia/Shanghai", action_kind="chat_message",
        action_text="报", plan_title="", plan_goal="", plan_steps=[])
    record = store.record_run(
        routine_id=routine["routine_id"], trigger="manual", reason="",
        status="success", result_text="已报", started_at=10.0,
        ended_at=11.0)
    task = ledger.get_task(record["run_id"])
    assert task is not None and task["source"] == "routine"
    assert task["status"] == "completed" and task["title"] == "晨报"
