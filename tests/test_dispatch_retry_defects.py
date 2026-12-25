"""派活失败 / retry 真缺陷回归（owner 复查 D1–D6）。

D1 未连模型失败原因被「重试耗尽」覆盖 → 结构化 model_unavailable、
   retryable=False、error 直达「连接模型」。
D2 created_at 必须是派活时刻，不是完成时刻；retry/replan 不改写。
D3 attempt_count 留痕：内核重试次数进任务卡，goal retry 累计。
D4 人工接管（human_hold）后 goal retry / replan 不得绕过（门下沉）。
D5 tasks-retry 成功 claim 必须结算；过期 lease 回收；再次重试不永久 409。
D6 并发 goal retry 只跑一个，另一个 409。
"""

import threading
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.gateway.ai_management import AIStateManager, GoalWorkError
from src.gateway.main import get_app
from src.gateway.task_ledger import reset_task_ledger_instances


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_TASK_DISPATCH_DB", str(tmp_path / "dispatch.db"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("JARVIS_TASK_LEDGER_DB", raising=False)
    monkeypatch.delenv("JARVIS_DEFAULT_ACCOUNT_ID", raising=False)
    AIStateManager._instance = None
    # identity 全局单例同样隔离：--noconftest 下两测同进程重复
    # register_root_account 会假红（conftest 本会重置）。
    import src.kernels.identity as _identity

    _identity._global_manager = None
    reset_task_ledger_instances()
    from src.integrations.paperclip.task_dispatch import (
        _reset_dispatch_store_for_tests,
    )

    _reset_dispatch_store_for_tests()
    yield
    _reset_dispatch_store_for_tests()
    reset_task_ledger_instances()
    _identity._global_manager = None
    AIStateManager._instance = None


def _seed_failed(mgr, goal_id="G-RETRY", *, created_at=1111.0, attempt_count=4):
    entry = {
        "goal_id": goal_id,
        "state": "failed",
        "natural_language": "整理周报",
        "scope": "L1",
        "error": "boom",
        "created_at": created_at,
        "owner_account_id": "alice",
        "tasks": [
            {"id": "t1", "name": "整理周报", "status": "failed",
             "result": None, "error": "boom", "assigned_agent": "emp-a1",
             "attempt_count": attempt_count},
        ],
    }
    with mgr._goal_lock:
        mgr._goals[goal_id] = entry
    mgr._save_goals()
    mgr._project_to_ledger(entry)
    return entry


class _StubResult:
    def __init__(self, tasks):
        self.tasks_payload = tasks
        self.replan_suggested = False
        self.state = "completed"
        self.goal_id = "stub"
        self.correlation_id = "stub"
        self.error = None


class _StubRuntime:
    def __init__(self, result, delay=0.0):
        self._result = result
        self.delay = delay
        self.calls = []

    def run_goal(self, **kwargs):
        self.calls.append(kwargs)
        if self.delay:
            time.sleep(self.delay)
        return self._result


def _stub_retry(monkeypatch, tasks, delay=0.0):
    stub = _StubRuntime(_StubResult(tasks), delay=delay)
    monkeypatch.setattr(AIStateManager, "_ensure_runtime", lambda self: stub)
    monkeypatch.setattr(
        AIStateManager, "_result_to_dict",
        staticmethod(lambda result, nl, scope: {
            "tasks": [dict(t) for t in result.tasks_payload],
            "evaluation": None, "artifacts": [],
            "created_at": time.time(),  # 完成时刻（旧行为）
        }),
    )
    return stub


# ── D1 ────────────────────────────────────────────────────────────────

def test_d1_tool_registry_model_unavailable_is_structured_non_retryable():
    from src.ai.llm_support import ModelUnavailable
    from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter

    def fn(**inputs):
        raise ModelUnavailable(
            "默认模型未配置：还没有可用的真实模型。请到「设置 → 模型与 Key」"
            "添加并启用一个默认模型后重试。")

    registry = ToolRegistry()
    registry.register(Tool(
        tool_id="model_tool", name="模型工具", version="1",
        description="调用默认模型",
        capability="model_cap", schema={}, fn=fn))
    registry.validate("model_tool")
    registry.approve("model_tool")
    registry.activate("model_tool")

    result = registry.execute("model_tool", {})
    assert result.success is False
    assert isinstance(result.output, dict)
    assert result.output["code"] == "model_unavailable"
    assert result.output["retryable"] is False
    assert "连接模型" in result.error

    # 明确失败结构化直达内核：不再抛 RuntimeError 把 code/retryable 丢掉
    envelope = ToolRouter(registry).as_capability_executor()("model_cap", {})
    assert envelope["success"] is False
    assert envelope["code"] == "model_unavailable"
    assert envelope["retryable"] is False
    assert "连接模型" in envelope["error"]


def test_d1_result_to_dict_model_error_not_covered_by_retry_exhaustion():
    raw = ("任务执行失败（已尝试 4 次）：默认模型未配置：还没有可用的真实模型。"
           "请到「设置 → 模型与 Key」添加并启用一个默认模型后重试。"
           "（重试耗尽：Max retries (3) exceeded）")
    task = SimpleNamespace(
        id="t1", name="写周报", description="", status="failed",
        capability_id="model_cap", assigned_agent=None,
        assignment_reason=None, produced=False, artifacts=[],
        inputs={}, dependencies=[], max_retries=3, timeout_seconds=30,
        result=None, error=raw, started_at=None, completed_at=None,
        retry_count=4,
    )
    result = SimpleNamespace(
        goal_id="G1", state="failed", correlation_id="c1", error=raw,
        replan_count=0, replan_suggested=False, memory_keys=[],
        persist_errors=[], trace=None,
        context=SimpleNamespace(plan=SimpleNamespace(tasks=[task])),
        evaluation=None, preflight_notices=[], decomposition_source=None,
    )
    entry = AIStateManager._result_to_dict(result, "写周报", "L1")
    assert "连接模型" in entry["error"]
    assert "多次重试" not in entry["error"]
    assert entry["error_code"] == "model_unavailable"
    assert entry["retryable"] is False
    card = entry["tasks"][0]
    assert "连接模型" in card["error"]
    assert card["error_code"] == "model_unavailable"
    assert card["retryable"] is False
    # D3：4 次真实尝试留痕（不是 max_retries=3）
    assert card["attempt_count"] == 4


# ── D2 + D3 ───────────────────────────────────────────────────────────

def test_d2_d3_retry_preserves_created_at_and_accumulates_attempts(monkeypatch):
    mgr = AIStateManager()
    _seed_failed(mgr, created_at=1111.0, attempt_count=4)
    _stub_retry(monkeypatch, [{
        "id": "new-id", "name": "整理周报", "status": "completed",
        "result": "done", "error": None, "assigned_agent": "emp-a1",
        "attempt_count": 1,
    }])
    entry = mgr.retry_task("G-RETRY", "t1")
    assert entry["created_at"] == 1111.0
    card = entry["tasks"][0]
    assert card["attempt_count"] == 5


def test_d2_created_at_is_dispatch_moment_not_completion(monkeypatch):
    mgr = AIStateManager()
    stub = _StubRuntime(_StubResult([]), delay=0.3)
    monkeypatch.setattr(AIStateManager, "_ensure_runtime", lambda self: stub)
    monkeypatch.setattr(
        AIStateManager, "_result_to_dict",
        staticmethod(lambda result, nl, scope: {
            "goal_id": "x", "state": "completed", "tasks": [],
            "evaluation": None, "artifacts": [], "error": None,
            "created_at": time.time(),
        }),
    )
    before = time.time()
    entry = mgr.create_and_execute_goal("做一件事", background=False)
    after = time.time()
    assert before <= entry["created_at"] <= before + 0.15
    assert entry["created_at"] < after - 0.15


# ── D4 ────────────────────────────────────────────────────────────────

def test_d4_goal_retry_blocked_by_human_hold(monkeypatch):
    mgr = AIStateManager()
    _seed_failed(mgr)
    mgr.task_ledger().takeover("G-RETRY", principal="alice", reason="接手")
    stub = _stub_retry(monkeypatch, [])
    with pytest.raises(GoalWorkError) as excinfo:
        mgr.retry_task("G-RETRY", "t1")
    assert excinfo.value.status_code == 409
    assert excinfo.value.code == "human_takeover_active"
    assert stub.calls == []


def test_d4_replan_blocked_by_human_hold(monkeypatch):
    mgr = AIStateManager()
    _seed_failed(mgr)
    mgr.task_ledger().takeover("G-RETRY", principal="alice", reason="接手")
    calls = []
    monkeypatch.setattr(
        AIStateManager, "_ensure_runtime",
        lambda self: SimpleNamespace(
            replan=lambda prior, **kw: calls.append(prior)))
    with pytest.raises(GoalWorkError) as excinfo:
        mgr.replan_goal("G-RETRY")
    assert excinfo.value.status_code == 409
    assert excinfo.value.code == "human_takeover_active"
    assert calls == []


# ── D6 ────────────────────────────────────────────────────────────────

def test_d6_concurrent_goal_retry_runs_once(monkeypatch):
    mgr = AIStateManager()
    _seed_failed(mgr)
    stub = _stub_retry(monkeypatch, [{
        "id": "new-id", "name": "整理周报", "status": "completed",
        "result": "done", "error": None, "assigned_agent": "emp-a1",
        "attempt_count": 1,
    }], delay=0.4)
    outcomes = []

    def run():
        try:
            outcomes.append(("ok", mgr.retry_task("G-RETRY", "t1")["state"]))
        except GoalWorkError as exc:
            outcomes.append(("err", exc.code))

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert sorted(outcomes) == [("err", "goal_running"), ("ok", "completed")]
    assert len(stub.calls) == 1


# ── D5 ────────────────────────────────────────────────────────────────

def _headers(subject="alice"):
    from src.security import get_jwt_handler

    token, _ = get_jwt_handler().create_token(
        subject=subject, metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


def test_d5_tasks_retry_settles_claim_and_can_retry_again(monkeypatch):
    from src.kernels.identity import get_identity_manager

    identity = get_identity_manager()
    identity.register_root_account("boss")
    identity.create_member_account(actor="boss", principal="alice")

    mgr = AIStateManager()
    _seed_failed(mgr)
    # 第一次重试仍失败（任务保持 failed），第二次必须还能派，不得永久 409
    _stub_retry(monkeypatch, [{
        "id": "new-id", "name": "整理周报", "status": "failed",
        "result": None, "error": "still boom", "assigned_agent": "emp-a1",
        "attempt_count": 1,
    }])
    client = TestClient(get_app())
    first = client.post("/v1/tasks/G-RETRY/retry", headers=_headers())
    assert first.status_code == 200, first.text
    second = client.post("/v1/tasks/G-RETRY/retry", headers=_headers())
    assert second.status_code == 200, second.text

    from src.integrations.paperclip.task_dispatch import get_dispatch_store

    store = get_dispatch_store()
    # 两次 claim 都已结算：没有活 claim 残留
    assert store.watchdog_scan()["expired_count"] == 0
    import sqlite3

    conn = sqlite3.connect(store.path)
    live = conn.execute(
        "SELECT COUNT(*) FROM execution_claims WHERE settled_at IS NULL"
    ).fetchone()[0]
    assert live == 0


def test_d5_tasks_retry_reclaims_expired_lease(monkeypatch):
    from src.integrations.paperclip.task_dispatch import get_dispatch_store
    from src.kernels.identity import get_identity_manager

    identity = get_identity_manager()
    identity.register_root_account("boss")
    identity.create_member_account(actor="boss", principal="alice")

    mgr = AIStateManager()
    _seed_failed(mgr)
    task = mgr.task_ledger().get_task("G-RETRY")
    store = get_dispatch_store()
    # 前任 claim 已过期且无心跳（崩溃残留）：不得永久挡住重试
    wake = store.request_wake(
        task_id="G-RETRY", space_id=str(task.get("space_id") or ""),
        agent_id="", source="task_retry",
        idempotency_key="task-retry:G-RETRY:t1:stale", now=time.time() - 10000)
    claimed = store.claim_dispatch(
        task_id="G-RETRY", space_id=str(task.get("space_id") or ""),
        agent_id="", wake_id=wake["wake_id"], lease_seconds=1,
        now=time.time() - 10000)
    assert claimed["claimed"] is True

    _stub_retry(monkeypatch, [{
        "id": "new-id", "name": "整理周报", "status": "completed",
        "result": "done", "error": None, "assigned_agent": "emp-a1",
        "attempt_count": 1,
    }])
    client = TestClient(get_app())
    resp = client.post("/v1/tasks/G-RETRY/retry", headers=_headers())
    assert resp.status_code == 200, resp.text
