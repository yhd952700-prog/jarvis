"""优先级调度 + 成本异常呈现（2026-12-20）。

口径：canonical 四档与 goal_task_graph 对齐
（low/medium/high/critical，默认 medium；urgent/normal 别名）；
有效优先级每等待 4 小时升一档封顶 critical，同档 FIFO。
真消费点：台账 claim_next / market 列表、DispatchQueue
start_next（resident_pump 认领路径）。成本异常设置行单通道
backend-d-status 含告警数/状态/最近异常员工+日期。
"""
from __future__ import annotations

import sqlite3
import statistics
import time

import pytest
from fastapi.testclient import TestClient

from src.common.task_priority import (
    AGING_PROMOTION_SECONDS,
    effective_priority,
    normalize_priority,
)
from src.gateway.task_ledger import LedgerError, TaskLedger

NOW = 1_800_000_000.0


def _seed(ledger, goal_id, *, priority=None, created=NOW, state="created",
          space="", owner="boss"):
    entry = {
        "goal_id": goal_id, "state": state,
        "natural_language": f"任务 {goal_id}", "owner_account_id": owner,
        "created_at": created, "tasks": [],
    }
    if priority is not None:
        entry["priority"] = priority
    if space:
        entry["space_id"] = space
    ledger.sync_goal(entry)


@pytest.fixture
def ledger(tmp_path):
    return TaskLedger(str(tmp_path / "ledger.db"))


# ── 语义归一 / aging ──────────────────────────────────────────

def test_priority_semantics_align_goal_graph():
    assert normalize_priority("critical") == "critical"
    assert normalize_priority("urgent") == "critical"
    assert normalize_priority("normal") == "medium"
    assert normalize_priority(None) is None
    assert normalize_priority("bogus") is None
    # TaskNode int 0-10 映射
    assert normalize_priority(10) == "critical"
    assert normalize_priority(7) == "high"
    assert normalize_priority(5) == "medium"
    assert normalize_priority(0) == "low"
    with pytest.raises(ValueError):
        normalize_priority("bogus", strict=True)


def test_aging_promotes_one_tier_per_4h_capped():
    assert effective_priority("low", NOW, now=NOW) == "low"
    assert effective_priority(
        "low", NOW - AGING_PROMOTION_SECONDS, now=NOW) == "medium"
    assert effective_priority(
        "low", NOW - 2 * AGING_PROMOTION_SECONDS, now=NOW) == "high"
    assert effective_priority(
        "low", NOW - 30 * AGING_PROMOTION_SECONDS, now=NOW) == "critical"
    assert effective_priority("critical", NOW, now=NOW) == "critical"


# ── 台账列 / 迁移 / 排序 / claim_next ─────────────────────────

def test_ledger_default_medium_and_priority_order_fifo(ledger):
    _seed(ledger, "low1", priority="low", created=NOW - 60)
    _seed(ledger, "crit1", priority="urgent", created=NOW - 10)
    _seed(ledger, "high1", priority="high", created=NOW - 50)
    _seed(ledger, "high2", priority="high", created=NOW - 40)
    _seed(ledger, "plain", created=NOW - 30)  # 缺省 medium
    page = ledger.list_tasks(sort_by="priority", now=NOW, limit=10)
    assert [t["task_id"] for t in page["items"]] == [
        "crit1", "high1", "high2", "plain", "low1"]
    by_id = {t["task_id"]: t for t in page["items"]}
    assert by_id["crit1"]["priority"] == "critical"  # 别名落 canonical
    assert by_id["plain"]["priority"] == "medium"
    # 过滤
    page = ledger.list_tasks(priority="high", limit=10)
    assert {t["task_id"] for t in page["items"]} == {"high1", "high2"}
    with pytest.raises(LedgerError) as exc:
        ledger.list_tasks(priority="bogus")
    assert exc.value.status_code == 400


def test_aging_old_low_beats_fresh_high_and_fifo_at_cap(ledger):
    # low 等了 8h -> 有效 high，且比新 high 更早（FIFO）先做。
    _seed(ledger, "old-low", priority="low",
          created=NOW - 2 * AGING_PROMOTION_SECONDS)
    _seed(ledger, "fresh-high", priority="high", created=NOW - 10)
    _seed(ledger, "fresh-crit", priority="critical", created=NOW - 5)
    page = ledger.list_tasks(sort_by="priority", now=NOW, limit=10)
    assert [t["task_id"] for t in page["items"]] == [
        "fresh-crit", "old-low", "fresh-high"]
    assert page["items"][1]["effective_priority"] in ("high", "critical")
    # low 等 12h+ -> 有效 critical，靠 FIFO 排在新 critical 前防饿死。
    _seed(ledger, "ancient-low", priority="low",
          created=NOW - 3 * AGING_PROMOTION_SECONDS - 60)
    page = ledger.list_tasks(sort_by="priority", now=NOW, limit=10)
    assert page["items"][0]["task_id"] == "ancient-low"


def test_claim_next_consumes_scheduling_order(ledger):
    _seed(ledger, "low1", priority="low", created=NOW - 100)
    _seed(ledger, "crit1", priority="critical", created=NOW - 10)
    _seed(ledger, "high1", priority="high", created=NOW - 50)
    order = []
    for _ in range(3):
        task = ledger.claim_next_task(
            assignee_id="bot-a", assignee_name="甲", actor="boss", now=NOW)
        assert task is not None
        order.append(task["task_id"])
    assert order == ["crit1", "high1", "low1"]
    assert ledger.claim_next_task(assignee_id="bot-a", now=NOW) is None


def test_claim_next_space_convergence(ledger):
    _seed(ledger, "crit-b", priority="critical", created=NOW - 10,
          space="space-b")
    _seed(ledger, "low-a", priority="low", created=NOW - 20,
          space="space-a")
    task = ledger.claim_next_task(
        assignee_id="bot-a", claimant_space_id="space-a", now=NOW)
    assert task["task_id"] == "low-a"  # 跨 Space 的 critical 不可认领
    assert ledger.get_task("crit-b")["status"] == "pending_assignment"


def test_set_priority_preserved_across_projection(ledger):
    _seed(ledger, "t1", priority="low", created=NOW)
    task = ledger.set_priority("t1", priority="urgent", actor="boss")
    assert task["priority"] == "critical"
    # 投影没带 priority：人工定的不被冲掉。
    _seed(ledger, "t1", created=NOW, state="pending")
    assert ledger.get_task("t1")["priority"] == "critical"
    with pytest.raises(LedgerError) as exc:
        ledger.set_priority("t1", priority="bogus")
    assert exc.value.status_code == 400
    assert ledger.get_task("t1")["priority"] == "critical"


def test_old_db_migration_adds_priority_keeps_data(tmp_path):
    db = str(tmp_path / "old.db")
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE tasks (task_id TEXT PRIMARY KEY, goal_id TEXT NOT NULL,"
        " title TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '',"
        " status TEXT NOT NULL, status_source TEXT NOT NULL DEFAULT '',"
        " assignee_type TEXT NOT NULL DEFAULT 'none',"
        " assignee_id TEXT NOT NULL DEFAULT '',"
        " assignee_name TEXT NOT NULL DEFAULT '',"
        " owner_account_id TEXT NOT NULL DEFAULT '', space_id TEXT,"
        " project_id TEXT, artifacts_json TEXT NOT NULL DEFAULT '[]',"
        " error TEXT, technical_detail TEXT, created_at REAL,"
        " started_at REAL, completed_at REAL, updated_at REAL NOT NULL,"
        " attempt_count INTEGER NOT NULL DEFAULT 0,"
        " archived INTEGER NOT NULL DEFAULT 0,"
        " human_hold INTEGER NOT NULL DEFAULT 0,"
        " deferred INTEGER NOT NULL DEFAULT 0,"
        " source TEXT NOT NULL DEFAULT 'goal', migration_id TEXT,"
        " last_seen_at REAL NOT NULL)")
    conn.execute(
        "INSERT INTO tasks(task_id, goal_id, title, status, created_at,"
        " updated_at, last_seen_at) VALUES('old1','old1','旧任务','pending',"
        " 1000, 1000, 1000)")
    conn.commit()
    conn.close()
    ledger = TaskLedger(db)
    task = ledger.get_task("old1")
    assert task["title"] == "旧任务"  # 数据不丢
    assert task["priority"] == "medium"  # 默认 normal/medium
    assert ledger.summary()["schema_version"] == 3
    assert ledger.summary()["by_priority"] == {"medium": 1}
    import os
    assert os.path.exists(db + ".pre-priority.bak")


# ── DispatchQueue / resident 认领路径真消费 ───────────────────

def test_dispatch_queue_start_next_priority_then_fifo(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a.json"))
    from src.gateway.a2a import DispatchQueue

    queue = DispatchQueue(max_concurrency=10, max_queue=50)
    now = time.time()
    queue.submit({"id": "low1", "priority": "low",
                  "created_at_epoch": now - 100})
    queue.submit({"id": "crit1", "priority": "urgent",
                  "created_at_epoch": now - 10})
    queue.submit({"id": "high1", "priority": "high",
                  "created_at_epoch": now - 50})
    queue.submit({"id": "plain", "created_at_epoch": now - 30})
    order = []
    while True:
        item = queue.start_next()
        if item is None:
            break
        order.append(item["id"])
        queue.finish(item["id"])
    assert order == ["crit1", "high1", "plain", "low1"]


def test_dispatch_queue_aging_old_low_first(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a.json"))
    from src.gateway.a2a import DispatchQueue

    queue = DispatchQueue(max_concurrency=10, max_queue=50)
    now = time.time()
    queue.submit({"id": "fresh-crit", "priority": "critical",
                  "created_at_epoch": now - 5})
    queue.submit({"id": "ancient-low", "priority": "low",
                  "created_at_epoch": now - 3 * AGING_PROMOTION_SECONDS - 60})
    assert queue.start_next()["id"] == "ancient-low"


# ── API：创建校验 / PATCH 跨 Space 负测 ───────────────────────

def test_goal_create_priority_validation():
    from pydantic import ValidationError

    from src.gateway.ai_management import AssignTaskRequest, GoalCreateRequest

    assert GoalCreateRequest(
        natural_language="x", priority="urgent").priority == "critical"
    assert AssignTaskRequest(
        instruction="x", employee_name="甲",
        priority="normal").priority == "medium"
    with pytest.raises(ValidationError):
        GoalCreateRequest(natural_language="x", priority="bogus")


@pytest.fixture()
def api_env(tmp_path, monkeypatch):
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.gateway.main import get_app
    from src.gateway.task_ledger import reset_task_ledger_instances
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import _reset_workbench_store

    # Unique accounts: the identity manager is process-global, so
    # reusing boss/alice/dave inherits suspension/epoch state from
    # earlier shard tests and the fresh token reads AUTH_TOKEN_INVALID.
    import uuid
    suffix = uuid.uuid4().hex[:8]
    names = {n: f"{n}-{suffix}" for n in ("boss", "alice", "bob", "dave")}
    manager = get_identity_manager()
    manager.register_root_account(names["boss"], permissions={"*"})
    for name in ("alice", "bob", "dave"):
        manager.register_self_service_account(names[name])
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "ledger.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    _reset_company_space_store()
    _reset_workbench_store()
    reset_task_ledger_instances()
    store = get_company_space_store()
    a = store.create_company("公司A", names["alice"])
    yield {"client": TestClient(get_app()), "store": store,
           "a": a["space_id"], "names": names}
    reset_task_ledger_instances()


def _auth(subject: str) -> dict:
    from src.security.jwt_handler import create_access_token

    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


def test_patch_priority_cross_space_negative(api_env):
    from src.gateway.task_ledger import get_task_ledger

    ledger = get_task_ledger()
    ledger.sync_goal({
        "goal_id": "task-a1", "natural_language": "甲公司任务",
        "state": "pending", "owner_account_id": api_env["names"]["dave"],
        "space_id": api_env["a"], "tasks": [], "priority": "low",
        "created_at": NOW,
    })
    c = api_env["client"]
    # dave 是 owner 但非甲 Space 成员：改优先级 404 零副作用。
    r = c.patch("/v1/tasks/task-a1/priority",
                json={"priority": "critical"}, headers=_auth(api_env["names"]["dave"]))
    assert r.status_code == 404, r.text
    assert ledger.get_task("task-a1")["priority"] == "low"
    # 批量 set_priority 同样 not_found 零副作用。
    r = c.post("/v1/tasks/batch", json={
        "action": "set_priority", "task_ids": ["task-a1"],
        "priority": "critical"}, headers=_auth(api_env["names"]["dave"]))
    assert r.status_code == 200, r.text
    assert r.json()["results"][0]["status"] == "not_found"
    assert ledger.get_task("task-a1")["priority"] == "low"
    # 正对照：入 Space 后可改；非法档位 400 不落盘。
    api_env["store"].add_member(api_env["a"], api_env["names"]["dave"], "member",
               actor=api_env["names"]["alice"])
    r = c.patch("/v1/tasks/task-a1/priority",
                json={"priority": "urgent"}, headers=_auth(api_env["names"]["dave"]))
    assert r.status_code == 200, r.text
    assert r.json()["task"]["priority"] == "critical"
    r = c.patch("/v1/tasks/task-a1/priority",
                json={"priority": "bogus"}, headers=_auth(api_env["names"]["dave"]))
    assert r.status_code == 400, r.text
    assert ledger.get_task("task-a1")["priority"] == "critical"
    # 列表 priority 过滤 + 调度序可达。
    r = c.get("/v1/tasks?priority=critical&sort_by=priority",
              headers=_auth(api_env["names"]["dave"]))
    assert r.status_code == 200 and "task-a1" in r.text, r.text


# ── 成本异常：突增注入 -> 设置行单通道呈现 ─────────────────────

def _rows(bot, costs):
    return [{"actor": bot, "created_at": f"2026-12-{i + 1:02d}T01:00:00",
             "cost": cost} for i, cost in enumerate(costs)]


def _outliers(values, threshold):
    if len(values) < 2:
        return []
    mean = statistics.fmean(values)
    std = statistics.stdev(values)
    if std == 0:
        return []
    return [i for i, v in enumerate(values)
            if abs((v - mean) / std) > threshold]


def _summary(values):
    return {"count": float(len(values)), "mean": statistics.fmean(values),
            "median": statistics.median(values),
            "std": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values), "max": max(values), "sum": sum(values)}


def test_cost_spike_surfaces_in_settings_row(tmp_path, monkeypatch):
    from src.ai import ops_console as ops
    from src.ai.ops_console import OpsStateStore, backend_d_status

    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    monkeypatch.setattr(
        ops, "_cost_anomaly_usage_rows",
        lambda: (_rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0]),
                 False))
    monkeypatch.setattr(
        "src.common.descriptive_stats.zscore_outlier_indices", _outliers)
    monkeypatch.setattr(
        "src.common.descriptive_stats.descriptive_summary", _summary)
    status = backend_d_status(store=OpsStateStore(tmp_path / "ops.json"))
    item = [i for i in status["items"] if i["id"] == "cost_anomaly"][0]
    assert item["tier"] == "degraded"  # 状态
    assert item["count"] >= 1  # 异常数
    assert "bot-a" in item["detail"]  # 最近异常员工
    assert "最近异常：bot-a（2026-12-07）" in item["detail"]


def test_set_priority_task_still_claimable(ledger):
    # 改优先级是调度输入不是人工接管：不得打 human_hold，
    # 否则 claim 拒绝、重要任务永远排不上（收口复核缺口）。
    _seed(ledger, "t-old", priority="high", created=NOW - 60)
    _seed(ledger, "t-boost", priority="low", created=NOW)
    ledger.set_priority("t-boost", priority="critical", actor="boss")
    assert ledger.get_task("t-boost")["human_hold"] is False
    claimed = ledger.claim_next_task(
        assignee_id="bot-1", assignee_name="员工一", now=NOW)
    assert claimed["task_id"] == "t-boost"
