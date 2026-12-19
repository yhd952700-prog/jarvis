"""Engine 节点级 durable 接线验收（2026-12-19 全球扩展第三批分片 A）。

证据口径：
1. 启用+Space：每节点 attempt 经 DBOS checkpoint，真杀进程后
   重启恢复，已完成节点不重跑（子进程硬杀实测）。
2. 审批节点不被 checkpoint 吞：分段在审批处正常结束、待办
   只建一份、决定后下一分段续跑且审批前节点不重跑。
3. 未启用零回归：行为与接线前一致，不建 DBOS 目录。
4. 无/非法 Space：如实登记 no_space/invalid_space 走非
   durable，不伪造 Space；启用+Space 但依赖缺失如实失败。
5. recovery_status 可查；跨 Space 读/续跑拒绝。
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from src.workflow.definition import normalise_definition  # noqa: E402
from src.workflow.durable import (  # noqa: E402
    DurableSpaceError,
    shutdown_durable_runner,
)
from src.workflow.engine import ExecutionBridge, NodeFailure, WorkflowRuntime  # noqa: E402
from src.workflow.store import StoreError, WorkflowStore  # noqa: E402


class FakeBridge(ExecutionBridge):
    def __init__(self) -> None:
        self.submitted: list[str] = []
        self.notices: list[str] = []
        self.fail_times = 0

    def submit_task(self, *, instruction, scope, project_id, owner_account_id, employee_name):
        self.submitted.append(instruction)
        if self.fail_times > 0:
            self.fail_times -= 1
            raise NodeFailure("模拟执行失败", code="fake_failure")
        return {"goal_id": f"goal-{len(self.submitted)}", "state": "running"}

    def run_agent(self, *, instruction, scope, project_id, owner_account_id,
                  employee_name, timeout_seconds, should_stop=None):
        self.submitted.append(instruction)
        return {"goal_id": "goal-agent", "state": "completed", "summary": "ok",
                "artifacts": [], "task_count": 1}

    def notify(self, *, message, level, run_id, definition_name, node_name):
        self.notices.append(message)
        return {"delivered": ["event"], "message": message}


def _definition(nodes, edges):
    return {
        "schema_version": 1, "name": "durable 测试流程", "description": "",
        "enabled": True, "variables": {}, "nodes": nodes, "edges": edges,
        "triggers": [{"type": "manual"}],
    }


def _record(store, payload, owner="root"):
    normalised = normalise_definition(payload, owner_account_id=owner, created_by=owner)
    return store.create_definition(normalised, owner_account_id=owner, created_by=owner)


def _task(node_id, instruction, **config):
    return {"id": node_id, "type": "task", "name": node_id,
            "config": {"instruction": instruction, **config}}


def _linear(*instructions):
    nodes = [{"id": "start", "type": "start", "name": "开始", "config": {}}]
    edges = []
    prev = "start"
    for index, instruction in enumerate(instructions):
        node_id = f"task{index + 1}"
        nodes.append(_task(node_id, instruction))
        edges.append({"from": prev, "to": node_id})
        prev = node_id
    nodes.append({"id": "end", "type": "end", "name": "结束", "config": {}})
    edges.append({"from": prev, "to": "end"})
    return _definition(nodes, edges)


def _approval_flow():
    return _definition(
        nodes=[
            {"id": "start", "type": "start", "name": "开始", "config": {}},
            _task("before", "审批前任务"),
            {"id": "ap", "type": "approval", "name": "人工审批",
             "config": {"operation": "确认执行", "approvers": ["root"]}},
            _task("after", "审批后任务"),
            {"id": "end", "type": "end", "name": "结束", "config": {}},
        ],
        edges=[
            {"from": "start", "to": "before"},
            {"from": "before", "to": "ap"},
            {"from": "ap", "to": "after"},
            {"from": "after", "to": "end"},
        ],
    )


def _wait_run(store, run_id, statuses, *, timeout=30.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        run = store.get_run(run_id)
        if run and run["status"] in statuses:
            return run
        time.sleep(0.05)
    raise AssertionError(f"运行 {run_id} 未到达 {statuses}：{store.get_run(run_id)}")


@pytest.fixture()
def store(tmp_path):
    return WorkflowStore(str(tmp_path / "workflow.db"))


@pytest.fixture()
def durable_env(tmp_path, monkeypatch):
    pytest.importorskip("dbos", reason='需可选 extra：pip install -e ".[dbos]"')
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    db_dir = str(tmp_path / "dbos")
    yield db_dir
    shutdown_durable_runner()


def _runtime(store, bridge, db_dir):
    return WorkflowRuntime(store, bridge, durable_db_dir=db_dir)


# ── 未启用零回归 / 无 Space 登记 ─────────────────────────────

def test_disabled_zero_regression(store, tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_DBOS_DURABLE", raising=False)
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, str(tmp_path / "dbos"))
    record = _record(store, _approval_flow())
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "waiting_approval"
    assert run["durable_state"] == ""
    assert not (tmp_path / "dbos").exists()
    approval = store.list_approvals(run_id=run["run_id"])[0]
    assert approval["space_id"] == "space-a"
    runtime.apply_approval_decision(approval["approval_id"], decision="approved",
                                    decided_by="root")
    done = _wait_run(store, run["run_id"], {"completed"})
    assert done["status"] == "completed"
    assert bridge.submitted == ["审批前任务", "审批后任务"]
    status = runtime.recovery_status(run["run_id"])
    assert status["state"] == "disabled"
    assert status["durable_enabled"] is False


def test_enabled_without_space_registered_not_forged(store, tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, str(tmp_path / "dbos"))
    record = _record(store, _linear("无 Space 任务"))
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False)
    assert run["status"] == "completed"
    assert run["durable_state"] == "no_space"
    assert run["space_id"] == ""
    assert not (tmp_path / "dbos").exists()
    assert runtime.recovery_status(run["run_id"])["state"] == "no_space"
    with pytest.raises(StoreError):
        runtime.resume_run(run["run_id"])


def test_enabled_invalid_space_registered(store, tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, str(tmp_path / "dbos"))
    record = _record(store, _linear("非法 Space 任务"))
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space:evil")
    assert run["status"] == "completed"
    assert run["durable_state"] == "invalid_space"
    assert run["space_id"] == ""
    assert runtime.recovery_status(run["run_id"])["state"] == "no_space"


def test_enabled_space_but_dbos_missing_fails_closed(store, tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    import src.workflow.durable as durable_mod

    def _missing():
        raise durable_mod.DurableUnavailableError("模拟可选依赖缺失")

    monkeypatch.setattr(durable_mod, "_import_dbos", _missing)
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, str(tmp_path / "dbos"))
    record = _record(store, _linear("不应执行"))
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "failed"
    assert run["error_code"] == "durable_unavailable"
    assert bridge.submitted == []


# ── 启用+Space：分段 / 审批 / 重试 / 并行 ────────────────────

def test_durable_linear_completes_and_status(store, durable_env):
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, _linear("第一步", "第二步"))
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "completed", run
    assert run["durable_state"] == "active"
    assert bridge.submitted == ["第一步", "第二步"]
    status = runtime.recovery_status(run["run_id"], space_id="space-a")
    assert status["state"] == "completed", status
    assert status["segment"] == 0
    assert status["workflow_id"] == f"jarvis-wf-v1:space-a:{run['run_id']}"


def test_durable_approval_segment_not_swallowed(store, durable_env):
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, _approval_flow())
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "waiting_approval", run
    assert bridge.submitted == ["审批前任务"]
    approvals = store.list_approvals(run_id=run["run_id"])
    assert len(approvals) == 1
    assert approvals[0]["status"] == "pending"
    assert approvals[0]["space_id"] == "space-a"
    status = runtime.recovery_status(run["run_id"])
    assert status["state"] == "completed"  # seg0 正常结束等待决定
    assert status["segment"] == 0
    # 等待期重驱恢复：不重复建待办、不重跑审批前节点
    result = runtime.recover_durable()
    assert result["enabled"] is True
    assert len(store.list_approvals(run_id=run["run_id"])) == 1
    assert bridge.submitted == ["审批前任务"]
    with pytest.raises(StoreError):
        runtime.resume_run(run["run_id"])
    runtime.apply_approval_decision(approvals[0]["approval_id"],
                                    decision="approved", decided_by="root")
    done = _wait_run(store, run["run_id"], {"completed"})
    assert done["durable_segment"] == 1
    assert bridge.submitted == ["审批前任务", "审批后任务"]
    assert len(store.list_approvals(run_id=run["run_id"])) == 1
    status = runtime.recovery_status(run["run_id"])
    assert status["state"] == "completed"
    assert status["segment"] == 1


def test_durable_approval_rejected(store, durable_env):
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, _approval_flow())
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    approval = store.list_approvals(run_id=run["run_id"])[0]
    runtime.apply_approval_decision(approval["approval_id"], decision="rejected",
                                    decided_by="root", comment="不行")
    done = store.get_run(run["run_id"])
    assert done["status"] == "cancelled"
    assert bridge.submitted == ["审批前任务"]


def test_durable_retry_then_success(store, durable_env):
    bridge = FakeBridge()
    bridge.fail_times = 1
    definition = _definition(
        nodes=[
            {"id": "start", "type": "start", "name": "开始", "config": {}},
            _task("flaky", "会失败一次", retry={"max_attempts": 2, "backoff_seconds": 0}),
            {"id": "end", "type": "end", "name": "结束", "config": {}},
        ],
        edges=[{"from": "start", "to": "flaky"}, {"from": "flaky", "to": "end"}],
    )
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, definition)
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "completed", run
    assert bridge.submitted == ["会失败一次", "会失败一次"]
    step = store.get_step_by_node(run["run_id"], "flaky")
    assert step["attempt"] == 2
    assert step["status"] == "completed"


def test_durable_failure_status_failed(store, durable_env):
    bridge = FakeBridge()
    bridge.fail_times = 5
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, _linear("必失败"))
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "failed"
    assert run["error_code"] == "fake_failure"
    assert runtime.recovery_status(run["run_id"])["state"] == "failed"
    # 已失败分段重驱不重跑节点
    with pytest.raises(StoreError):
        runtime.resume_run(run["run_id"])
    assert bridge.submitted == ["必失败"]


def test_durable_parallel_branches(store, durable_env):
    bridge = FakeBridge()
    definition = _definition(
        nodes=[
            {"id": "start", "type": "start", "name": "开始", "config": {}},
            {"id": "fork", "type": "parallel", "name": "并行", "config": {}},
            {"id": "left", "type": "notify", "name": "左", "config": {"message": "左"}},
            {"id": "right", "type": "notify", "name": "右", "config": {"message": "右"}},
            {"id": "join", "type": "join", "name": "汇聚", "config": {"mode": "all"}},
            {"id": "end", "type": "end", "name": "结束", "config": {}},
        ],
        edges=[
            {"from": "start", "to": "fork"},
            {"from": "fork", "to": "left"}, {"from": "fork", "to": "right"},
            {"from": "left", "to": "join"}, {"from": "right", "to": "join"},
            {"from": "join", "to": "end"},
        ],
    )
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, definition)
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "completed", run
    assert sorted(bridge.notices) == ["右", "左"]


# ── Space 负测 ───────────────────────────────────────────────

def test_cross_space_read_and_resume_rejected(store, durable_env):
    bridge = FakeBridge()
    runtime = _runtime(store, bridge, durable_env)
    record = _record(store, _linear("Space A 任务"))
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False, space_id="space-a")
    assert run["status"] == "completed"
    with pytest.raises(DurableSpaceError):
        runtime.recovery_status(run["run_id"], space_id="space-b")
    with pytest.raises(DurableSpaceError):
        runtime.resume_run(run["run_id"], space_id="space-b")
    # 分段 body 以他 Space 身份重建直接拒绝，不执行节点
    body = runtime._make_segment_body("space-b", run["run_id"], 0, "start")
    with pytest.raises(DurableSpaceError):
        body(lambda key, fn: fn(), lambda seconds: None)
    assert bridge.submitted == ["Space A 任务"]


# ── 真杀进程恢复 ─────────────────────────────────────────────

HARNESS = """
import os, sys, time
sys.path.insert(0, os.environ["REPO_ROOT"])
from src.workflow.definition import normalise_definition
from src.workflow.engine import ExecutionBridge, WorkflowRuntime
from src.workflow.store import WorkflowStore

store_path, db_dir, log_path, mode = sys.argv[1:5]

class Bridge(ExecutionBridge):
    def submit_task(self, *, instruction, scope, project_id,
                    owner_account_id, employee_name):
        if instruction == "kill-me" and mode == "kill":
            print("HARD KILL inside kill-me", flush=True)
            os._exit(17)
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(instruction + "\\n")
        return {"goal_id": "goal-" + instruction, "state": "running"}
    def run_agent(self, **kwargs):
        raise AssertionError("unused")
    def notify(self, **kwargs):
        return {"delivered": ["event"]}

store = WorkflowStore(store_path)
runtime = WorkflowRuntime(store, Bridge(), durable_db_dir=db_dir)
if mode == "kill":
    definition = {
        "schema_version": 1, "name": "kill flow", "description": "",
        "enabled": True, "variables": {},
        "nodes": [
            {"id": "start", "type": "start", "name": "start", "config": {}},
            {"id": "t1", "type": "task", "name": "t1",
             "config": {"instruction": "one"}},
            {"id": "t2", "type": "task", "name": "t2",
             "config": {"instruction": "kill-me"}},
            {"id": "t3", "type": "task", "name": "t3",
             "config": {"instruction": "three"}},
            {"id": "end", "type": "end", "name": "end", "config": {}},
        ],
        "edges": [
            {"from": "start", "to": "t1"}, {"from": "t1", "to": "t2"},
            {"from": "t2", "to": "t3"}, {"from": "t3", "to": "end"},
        ],
        "triggers": [{"type": "manual"}],
    }
    normalised = normalise_definition(definition, owner_account_id="root",
                                      created_by="root")
    record = store.create_definition(normalised, owner_account_id="root",
                                     created_by="root")
    run = runtime.start_run(record, submitted_by="root",
                            owner_account_id="root", background=False,
                            space_id="space-a")
    print("RUN", run["run_id"], run["status"], flush=True)
else:
    result = runtime.recover_durable()
    print("RECOVER", result, flush=True)
    deadline = time.time() + 60
    while time.time() < deadline:
        runs = store.list_runs(limit=5)
        if runs and runs[0]["status"] in ("completed", "failed", "cancelled"):
            print("FINAL", runs[0]["run_id"], runs[0]["status"], flush=True)
            status = runtime.recovery_status(runs[0]["run_id"])
            print("RECOVERY", status["state"], status["segment"], flush=True)
            break
        time.sleep(0.2)
"""


def test_hard_kill_restart_completed_nodes_not_rerun(tmp_path, monkeypatch):
    pytest.importorskip("dbos", reason='需可选 extra：pip install -e ".[dbos]"')
    harness = tmp_path / "harness.py"
    harness.write_text(HARNESS, encoding="utf-8")
    env = os.environ.copy()
    env["REPO_ROOT"] = str(REPO_ROOT)
    env["JARVIS_DBOS_DURABLE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO_ROOT)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
    )
    args = [sys.executable, str(harness), str(tmp_path / "workflow.db"),
            str(tmp_path / "dbos"), str(tmp_path / "steps.log")]
    first = subprocess.run([*args, "kill"], cwd=str(REPO_ROOT), env=env,
                           capture_output=True, text=True, timeout=180)
    assert first.returncode != 0, first.stdout + first.stderr
    assert "HARD KILL inside kill-me" in first.stdout
    log = tmp_path / "steps.log"
    assert log.read_text(encoding="utf-8").splitlines() == ["one"]

    second = subprocess.run([*args, "recover"], cwd=str(REPO_ROOT), env=env,
                            capture_output=True, text=True, timeout=180)
    assert second.returncode == 0, second.stdout + second.stderr
    assert "FINAL" in second.stdout and "completed" in second.stdout
    assert "RECOVERY completed 0" in second.stdout
    # 已完成 one 不重跑；未完成 kill-me 续跑一次；three 随后执行
    assert log.read_text(encoding="utf-8").splitlines() == ["one", "kill-me", "three"]


# ── store 迁移 ───────────────────────────────────────────────

def test_store_migration_adds_durable_columns(tmp_path):
    import sqlite3

    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE workflow_runs (run_id TEXT PRIMARY KEY, def_id TEXT NOT NULL,"
        " def_version INTEGER NOT NULL DEFAULT 1, definition_json TEXT NOT NULL,"
        " name TEXT NOT NULL DEFAULT '', status TEXT NOT NULL,"
        " trigger_type TEXT NOT NULL DEFAULT 'manual',"
        " trigger_payload_json TEXT NOT NULL DEFAULT '{}',"
        " inputs_json TEXT NOT NULL DEFAULT '{}',"
        " variables_json TEXT NOT NULL DEFAULT '{}',"
        " owner_account_id TEXT NOT NULL DEFAULT '',"
        " submitted_by TEXT NOT NULL DEFAULT '', current_node_id TEXT,"
        " outcome TEXT NOT NULL DEFAULT '', error TEXT, error_code TEXT,"
        " created_at REAL NOT NULL, started_at REAL, finished_at REAL,"
        " updated_at REAL NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE workflow_steps (step_id TEXT PRIMARY KEY, run_id TEXT NOT NULL,"
        " node_id TEXT NOT NULL, node_type TEXT NOT NULL, name TEXT NOT NULL DEFAULT '',"
        " seq INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL,"
        " attempt INTEGER NOT NULL DEFAULT 1, inputs_json TEXT NOT NULL DEFAULT '{}',"
        " outputs_json TEXT NOT NULL DEFAULT '{}', error TEXT, error_code TEXT,"
        " duration_ms REAL, started_at REAL, finished_at REAL,"
        " updated_at REAL NOT NULL, UNIQUE(run_id, node_id))"
    )
    conn.commit()
    conn.close()
    store = WorkflowStore(str(path))
    record = _record(store, _linear("迁移后任务"))
    bridge = FakeBridge()
    runtime = WorkflowRuntime(store, bridge)
    run = runtime.start_run(record, submitted_by="root", owner_account_id="root",
                            background=False)
    assert run["status"] == "completed"
    assert run["space_id"] == "" and run["durable_state"] == ""
    assert run["durable_segment"] == 0


# ── gateway 服务端盖章 ───────────────────────────────────────

def test_gateway_stamps_space_from_bot_not_client(tmp_path, monkeypatch):
    """客户端 inputs 里的 space 剥除；durable 身份只认员工记录。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    import src.avatar_state_adapters as avatar_module
    import src.workflow.engine as engine_module
    import src.workflow.store as store_module
    from src.gateway.workflow import build_router

    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "gw.db"))
    monkeypatch.delenv("JARVIS_DBOS_DURABLE", raising=False)
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    bridge = FakeBridge()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=bridge)
    engine_module._runtime = runtime
    monkeypatch.setattr(avatar_module, "resolve_known_bot_id", lambda bot_id: bot_id)
    monkeypatch.setattr(avatar_module, "resolve_bot_space_id", lambda bot_id: "space-bot")
    try:
        app = FastAPI()
        app.include_router(build_router())
        with TestClient(app) as client:
            record = _record(store_module.get_workflow_store(), _linear("盖章任务"))
            response = client.post(
                f"/v1/workflow/definitions/{record['def_id']}/run",
                json={
                    "bot_id": "bot-1",
                    "inputs": {"space_id": "space-evil", "space": "space-evil"},
                },
            )
            assert response.status_code == 201, response.text
            run = response.json()["run"]
            assert run["space_id"] == "space-bot"
            assert "space_id" not in run["inputs"]
            assert "space" not in run["inputs"]
            recovery = client.get(f"/v1/workflow/runs/{run['run_id']}/recovery")
            assert recovery.status_code == 200, recovery.text
            assert recovery.json()["recovery"]["space_id"] == "space-bot"
            assert recovery.json()["recovery"]["state"] == "disabled"
    finally:
        engine_module.reset_workflow_runtime()
        store_module.reset_workflow_stores()
