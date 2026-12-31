"""交付验证清单端点测试（``/v1/verification/checklist``）。

可证伪点：有证据的条目为 passed、缺证据的为 pending 且 evidence 为
None（不造假）、人工打勾落审计且重复打勾不重复写审计、找不到 run
一律 404、打勾事件本身不计入审计留痕证据（防循环自证）。

隔离：工作流库指到 tmp（JARVIS_WORKFLOW_DB），审计库由 conftest 的
autouse fixture 指到每用例独占目录；不碰现行树与真实网关端口。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.audit as audit_module
import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.verification import MANUAL_CHECK_ACTION, build_router
from src.workflow.engine import WorkflowRuntime


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow_verif.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    yield {"store": store_module.get_workflow_store()}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(build_router(lambda: ROOT))
    return TestClient(app)


def _make_run(store, *, status="pending"):
    definition = store.create_definition(
        {"name": "verify-flow", "nodes": []},
        owner_account_id="root",
        created_by="root",
    )
    run = store.create_run(
        {"name": "verify-flow", "nodes": []},
        def_id=definition["def_id"],
        def_version=1,
        trigger_type="manual",
        trigger_payload={},
        inputs={},
        owner_account_id="root",
        submitted_by="root",
    )
    if status != "pending":
        store.finish_run(run["run_id"], status=status)
        run = store.get_run(run["run_id"])
    return run


def _complete_step(store, run_id, node_id="n1"):
    step = store.begin_step(
        run_id, node={"id": node_id, "type": "task", "name": f"步骤 {node_id}"},
        seq=0, inputs={},
    )
    return store.finish_step(step["step_id"], status="completed", outputs={"ok": True})


def _fail_step(store, run_id, node_id="n1"):
    step = store.begin_step(
        run_id, node={"id": node_id, "type": "task", "name": f"步骤 {node_id}"},
        seq=0, inputs={},
    )
    return store.finish_step(
        step["step_id"], status="failed", error="boom", error_code="E1"
    )


def _audit_event(run_id, action="workflow.run.completed"):
    audit_module.log_event(
        audit_module.AuditEventType.STATE_CHANGE,
        "root",
        audit_module.AuditScope.L1,
        "success",
        {"action": action},
        correlation_id=run_id,
    )


def _get(client, run_id):
    response = client.get("/v1/verification/checklist", params={"run_id": run_id})
    assert response.status_code == 200, response.text
    return response.json()


def _items(payload):
    return {item["id"]: item for item in payload["items"]}


# ── 有证据 → passed；缺证据 → pending 且不造假 ──────────────────

def test_completed_run_with_evidence_all_passed(env):
    store = env["store"]
    run = _make_run(store, status="completed")
    _complete_step(store, run["run_id"])
    _audit_event(run["run_id"])
    approval = store.create_approval(
        run_id=run["run_id"], step_id="", node_id="n1", def_id=run["def_id"],
        title="批", operation="op", reason="", approvers=["root"],
        submitted_by="root", owner_account_id="root", timeout_seconds=1800,
    )
    store.decide_approval(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    with _client() as client:
        payload = _get(client, run["run_id"])
    items = _items(payload)
    for item_id in (
        "run_completed", "steps_all_completed", "audit_trail_present",
        "audit_chain_intact", "approvals_resolved",
    ):
        assert items[item_id]["status"] == "passed", item_id
        assert items[item_id]["evidence"], item_id
        assert items[item_id]["checked_at"], item_id
    # 全树查无按 run 关联的落盘源：恒 pending，evidence 为 None。
    for item_id in ("teach_record", "test_results"):
        assert items[item_id]["status"] == "pending", item_id
        assert items[item_id]["evidence"] is None, item_id
        assert items[item_id]["checked_at"] is None, item_id
    assert payload["summary"] == {
        "total": 7, "passed": 5, "failed": 0, "pending": 2,
    }


def test_missing_evidence_all_pending_no_fabrication(env):
    store = env["store"]
    run = _make_run(store)
    with _client() as client:
        payload = _get(client, run["run_id"])
    items = _items(payload)
    assert len(items) == 7
    for item_id, item in items.items():
        assert item["status"] == "pending", item_id
        assert item["evidence"] is None, item_id
        assert item["checked_at"] is None, item_id
    assert payload["summary"] == {
        "total": 7, "passed": 0, "failed": 0, "pending": 7,
    }


def test_failed_run_and_failed_step_are_failed(env):
    store = env["store"]
    run = _make_run(store, status="failed")
    _fail_step(store, run["run_id"])
    with _client() as client:
        payload = _get(client, run["run_id"])
    items = _items(payload)
    assert items["run_completed"]["status"] == "failed"
    assert "failed" in items["run_completed"]["evidence"]
    assert items["steps_all_completed"]["status"] == "failed"
    assert "n1:failed" in items["steps_all_completed"]["evidence"]


# ── 人工打勾 ───────────────────────────────────────────────────

def test_manual_check_writes_audit(env):
    store = env["store"]
    run = _make_run(store)
    with _client() as client:
        response = client.post(
            "/v1/verification/checklist/teach_record/check",
            json={"run_id": run["run_id"], "comment": "已核对示教录像"},
        )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["already_checked"] is False
    assert body["item"]["status"] == "passed"
    assert body["item"]["checked_by"] == "root"
    assert "已核对示教录像" in body["item"]["evidence"]
    events = audit_module.audit_query(correlation_id=run["run_id"])
    checks = [
        event for event in events
        if (event.get("details") or {}).get("action") == MANUAL_CHECK_ACTION
    ]
    assert len(checks) == 1
    assert checks[0]["details"]["item_id"] == "teach_record"
    # actor 身份以事件 principal_id 为准：details 写盘时过脱敏，
    # details 里的 actor 会被改写为占位符 "<用户>"，不是真实身份。
    assert checks[0]["principal_id"] == "root"
    with _client() as client:
        payload = _get(client, run["run_id"])
    assert _items(payload)["teach_record"]["status"] == "passed"


def test_manual_check_idempotent_no_duplicate_audit(env):
    store = env["store"]
    run = _make_run(store)
    with _client() as client:
        first = client.post(
            "/v1/verification/checklist/test_results/check",
            json={"run_id": run["run_id"]},
        )
        assert first.status_code == 200, first.text
        second = client.post(
            "/v1/verification/checklist/test_results/check",
            json={"run_id": run["run_id"]},
        )
    assert second.status_code == 200, second.text
    assert second.json()["already_checked"] is True
    assert second.json()["item"]["status"] == "passed"
    events = audit_module.audit_query(correlation_id=run["run_id"])
    checks = [
        event for event in events
        if (event.get("details") or {}).get("action") == MANUAL_CHECK_ACTION
    ]
    assert len(checks) == 1


def test_manual_check_on_auto_passed_item_writes_no_audit(env):
    store = env["store"]
    run = _make_run(store, status="completed")
    with _client() as client:
        response = client.post(
            "/v1/verification/checklist/run_completed/check",
            json={"run_id": run["run_id"]},
        )
    assert response.status_code == 200, response.text
    assert response.json()["already_checked"] is True
    assert response.json()["item"]["status"] == "passed"
    events = audit_module.audit_query(correlation_id=run["run_id"])
    assert not [
        event for event in events
        if (event.get("details") or {}).get("action") == MANUAL_CHECK_ACTION
    ]


def test_manual_check_cannot_override_failed_item(env):
    store = env["store"]
    run = _make_run(store, status="failed")
    with _client() as client:
        response = client.post(
            "/v1/verification/checklist/run_completed/check",
            json={"run_id": run["run_id"]},
        )
    assert response.status_code == 409, response.text
    assert response.json()["detail"]["code"] == "checklist_item_failed"
    events = audit_module.audit_query(correlation_id=run["run_id"])
    assert not [
        event for event in events
        if (event.get("details") or {}).get("action") == MANUAL_CHECK_ACTION
    ]


def test_manual_check_does_not_create_audit_trail_evidence(env):
    """防循环自证：只打勾，不产生任何真实审计事件时，审计留痕仍 pending。"""
    store = env["store"]
    run = _make_run(store)
    with _client() as client:
        response = client.post(
            "/v1/verification/checklist/teach_record/check",
            json={"run_id": run["run_id"]},
        )
        assert response.status_code == 200, response.text
        payload = _get(client, run["run_id"])
    items = _items(payload)
    assert items["teach_record"]["status"] == "passed"
    assert items["audit_trail_present"]["status"] == "pending"
    assert items["audit_trail_present"]["evidence"] is None


# ── 404 ────────────────────────────────────────────────────────

def test_unknown_run_404(env):
    with _client() as client:
        response = client.get(
            "/v1/verification/checklist", params={"run_id": "run_nope"}
        )
        assert response.status_code == 404, response.text
        assert response.json()["detail"]["code"] == "run_not_found"
        response = client.post(
            "/v1/verification/checklist/teach_record/check",
            json={"run_id": "run_nope"},
        )
        assert response.status_code == 404, response.text
        assert response.json()["detail"]["code"] == "run_not_found"


def test_unknown_item_404(env):
    store = env["store"]
    run = _make_run(store)
    with _client() as client:
        response = client.post(
            "/v1/verification/checklist/no_such_item/check",
            json={"run_id": run["run_id"]},
        )
    assert response.status_code == 404, response.text
    assert response.json()["detail"]["code"] == "checklist_item_not_found"
