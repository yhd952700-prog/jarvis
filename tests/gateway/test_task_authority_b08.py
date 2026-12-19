"""B-08 Task 五账定版守卫（2026-12-19）。

- 唯一权威登记：TASK_LEDGER_AUTHORITY 恰好一账 authority，五账齐全；
- 禁新 task 表：src 内 task 类建表/ORM 表名与登记 allowlist 对账，
  新增 task 表必须先改登记并说明为何不进台账；
- legacy scaffold 写面只读 409（legacy_task_read_only），读面保留；
- 跨 Space 负测：台账按 space_id 过滤互不可见，无主行不进任何 Space；
- spaces 网关面无 legacy 写代码路径（converge 死分支已删）。
"""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.task_ledger import TASK_LEDGER_AUTHORITY, TaskLedger

REPO_ROOT = Path(__file__).resolve().parents[2]

# 已登记的 task 类表（文件相对路径, 表名）。新表进此表前必须先改
# TASK_LEDGER_AUTHORITY 登记并在 B-08 台账说明理由。
_KNOWN_TASK_TABLES = {
    ("src/gateway/task_ledger.py", "tasks"),
    ("src/gateway/task_ledger.py", "task_steps"),
    ("src/gateway/task_ledger.py", "task_runs"),
    ("src/ai/team_store.py", "team_tasks"),
    ("src/team/store.py", "team_tasks"),
    ("src/team/store.py", "team_subtasks"),
    ("src/spaces/store.py", "space_tasks"),
    ("src/integrations/task_drafts.py", "task_drafts"),
    ("src/tasks/sqlite_broker.py", "task_queue"),
    ("src/integrations/orm_models.py", "tasks"),
    ("src/integrations/orm_models.py", "agent_task_queue"),
}

_CREATE_RE = re.compile(
    r"CREATE TABLE(?:\s+IF NOT EXISTS)?\s+([a-z_]*task[a-z_]*)", re.I)
_TABLENAME_RE = re.compile(r'__tablename__\s*=\s*"([a-z_]*task[a-z_]*)"')


def test_exactly_one_task_authority_registered():
    authorities = [k for k, v in TASK_LEDGER_AUTHORITY.items()
                   if v["role"] == "authority"]
    assert authorities == ["task_ledger"]
    # 五账 + 附加面齐全，角色词表封闭
    assert {"task_ledger", "goals_json", "ai_team_store", "team_store",
            "space_task_wall"} <= set(TASK_LEDGER_AUTHORITY)
    assert {v["role"] for v in TASK_LEDGER_AUTHORITY.values()} <= {
        "authority", "execution", "wall", "legacy_readonly",
        "pre_task", "scheduling"}
    for entry in TASK_LEDGER_AUTHORITY.values():
        assert entry["store"] and entry["write"] and entry["read"]


def test_no_unregistered_task_tables():
    found = set()
    for path in (REPO_ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = str(path.relative_to(REPO_ROOT))
        for name in _CREATE_RE.findall(text) + _TABLENAME_RE.findall(text):
            found.add((rel, name.lower()))
    assert found == _KNOWN_TASK_TABLES, (
        f"task 表与 B-08 登记不一致: 新增={sorted(found - _KNOWN_TASK_TABLES)} "
        f"消失={sorted(_KNOWN_TASK_TABLES - found)}")


def test_legacy_scaffold_writes_are_409_read_only():
    from src.api import tasks_api

    app = FastAPI()
    app.include_router(tasks_api.router)
    with TestClient(app) as client:
        for method, url, body in [
            ("POST", "/tasks", {"title": "x"}),
            ("PUT", "/tasks/any", {"status": "running"}),
            ("DELETE", "/tasks/any", None),
            ("POST", "/tasks/any/execute", {}),
            ("POST", "/tasks/any/cancel", None),
        ]:
            resp = client.request(method, url, json=body)
            assert resp.status_code == 409, (method, url, resp.text)
            assert resp.json()["detail"]["code"] == "legacy_task_read_only"
        # 读面保留 scaffold 形状，未知 id 404
        assert client.get("/tasks").status_code == 200
        assert client.get("/tasks/no-such").status_code == 404


def test_spaces_gateway_has_no_legacy_write_branch():
    text = (REPO_ROOT / "src/gateway/spaces.py").read_text(encoding="utf-8")
    assert "converge_enabled" not in text
    # legacy store 只在 _adapter 里作只读可见来源，不作写目标
    assert text.count("get_space_store()") == 1


def _entry(goal_id, space_id, owner):
    return {
        "goal_id": goal_id, "state": "executing",
        "natural_language": f"task {goal_id}", "space_id": space_id,
        "owner_account_id": owner, "tasks": [],
    }


def test_ledger_cross_space_isolation(tmp_path):
    ledger = TaskLedger(str(tmp_path / "jarvis_tasks.db"))
    ledger.sync_goal(_entry("goal-a", "space-a", "alice"))
    ledger.sync_goal(_entry("goal-b", "space-b", "bob"))
    ledger.sync_goal(_entry("goal-none", "", "alice"))

    in_a = ledger.list_tasks(space_id="space-a", limit=50)
    assert [t["task_id"] for t in in_a["items"]] == ["goal-a"]
    in_b = ledger.list_tasks(space_id="space-b", limit=50)
    assert [t["task_id"] for t in in_b["items"]] == ["goal-b"]
    # 无主行（space_id NULL）不进任何 Space；按 owner 亦隔离
    assert ledger.list_tasks(space_id="space-c", limit=50)["total"] == 0
    alice = ledger.list_tasks(owners=["alice"], limit=50)
    assert {t["task_id"] for t in alice["items"]} == {"goal-a", "goal-none"}
    ledger.close()
