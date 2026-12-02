"""R6 Fix-C 定向测试：R6-4 改后重审态 + R6-7 同名例程提示。"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.tasks.routines as routines_module
import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import build_router as build_approvals_router
from src.gateway.plans import build_router as build_plans_router
from src.gateway.routines import build_router as build_routines_router
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import StoreError

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)
ROOT2 = GoalViewer(principal="root2", subtree=("root2",), is_root=True)


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("LIUHAO_WORKFLOW_DB", str(tmp_path / "workflow_r6c.db"))
    monkeypatch.setenv("LIUHAO_ROUTINES_DB", str(tmp_path / "routines_r6c.db"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    routines_module.reset_routine_store()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    yield {"store": store_module.get_workflow_store()}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    routines_module.reset_routine_store()


def _client(viewer):
    app = FastAPI()
    app.include_router(build_plans_router(lambda: viewer))
    app.include_router(build_approvals_router(lambda: viewer))
    app.include_router(build_routines_router(lambda: viewer))
    return TestClient(app)


def _plan_payload(title="R6-4 计划"):
    return {
        "title": title,
        "goal": "验证改后重审",
        "steps": [
            {
                "title": "第一步",
                "what": "做点事",
                "assignee": "researcher",
                "risk": "low",
            }
        ],
    }


def _approved_plan(client):
    created = client.post("/v1/plans", json=_plan_payload())
    assert created.status_code == 201, created.text
    plan = created.json()["plan"]
    plan_id = plan["plan_id"]
    submitted = client.post(f"/v1/plans/{plan_id}/submit")
    assert submitted.status_code == 200, submitted.text
    old_approval_id = submitted.json()["plan"]["approval_id"]
    approved = client.post(f"/v1/plans/{plan_id}/approve", json={})
    assert approved.status_code == 200, approved.text
    assert approved.json()["plan"]["status"] == "approved"
    return plan_id, old_approval_id


# ── R6-4：store 层 supersede ────────────────────────────────────────


def test_supersede_approval_from_approved_keeps_history(env):
    store = env["store"]
    approval = store.create_approval(
        run_id="", step_id="", node_id="", def_id="plan", title="t",
        operation="op", reason="r", approvers=["root"], submitted_by="root",
        owner_account_id="root", timeout_seconds=0, kind="plan", ref_id="pl_x",
    )
    decided = store.decide_approval(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    assert decided["status"] == "approved"
    superseded = store.supersede_approval(
        approval["approval_id"], superseded_by="ap_new", comment="已修改，重新审批"
    )
    assert superseded["status"] == "superseded"
    assert superseded["superseded_by"] == "ap_new"
    # 批准历史原样保留：谁批的、什么时候批的都不改。
    assert superseded["decided_by"] == "root"
    assert superseded["decided_at"] == decided["decided_at"]
    # 再取代 / 再决定一律 409。
    with pytest.raises(StoreError) as exc:
        store.supersede_approval(approval["approval_id"], superseded_by="ap_new2")
    assert exc.value.status_code == 409
    with pytest.raises(StoreError) as exc:
        store.decide_approval(
            approval["approval_id"], decision="approved", decided_by="root"
        )
    assert exc.value.status_code == 409


def test_supersede_approval_from_pending_and_expired(env):
    store = env["store"]
    pending = store.create_approval(
        run_id="", step_id="", node_id="", def_id="plan", title="t",
        operation="op", reason="r", approvers=["root"], submitted_by="root",
        owner_account_id="root", timeout_seconds=0, kind="plan", ref_id="pl_y",
    )
    superseded = store.supersede_approval(
        pending["approval_id"], superseded_by="ap_new", comment="已修改，重新审批"
    )
    assert superseded["status"] == "superseded"
    # 已过期的审批是终态，不能再取代。
    expiring = store.create_approval(
        run_id="", step_id="", node_id="", def_id="plan", title="t",
        operation="op", reason="r", approvers=["root"], submitted_by="root",
        owner_account_id="root", timeout_seconds=60, kind="plan", ref_id="pl_z",
    )
    import time as _time

    store.expire_overdue_approvals(now=_time.time() + 3600)
    assert store.get_approval(expiring["approval_id"])["status"] == "expired"
    with pytest.raises(StoreError) as exc:
        store.supersede_approval(expiring["approval_id"], superseded_by="ap_new")
    assert exc.value.status_code == 409


# ── R6-4：改已批准的计划 → 重回待审，旧批准作废 ─────────────────────


def test_amend_approved_plan_reopens_review(env):
    with _client(ROOT) as client:
        plan_id, old_approval_id = _approved_plan(client)
        amended = client.post(
            f"/v1/plans/{plan_id}/amend", json={"title": "R6-4 计划（改过）"}
        )
        assert amended.status_code == 200, amended.text
        plan = amended.json()["plan"]
        assert plan["status"] == "pending_approval"
        assert plan["version"] == 2
        assert plan["title"] == "R6-4 计划（改过）"
        new_approval_id = plan["approval_id"]
        assert new_approval_id != old_approval_id
        assert plan["approval"]["status"] == "pending"
        # 旧批准已作废：不再是 approved，且指回新审批。
        old = client.get(f"/v1/approvals/{old_approval_id}").json()["approval"]
        assert old["status"] == "superseded"
        assert old["superseded_by"] == new_approval_id
        assert old["decided_by"] == "root"
        # 旧审批再也批不动。
        decide = client.post(f"/v1/approvals/{old_approval_id}/approve", json={})
        assert decide.status_code == 409, decide.text
        # 新审批可以正常批；批完计划回到 approved。
        approved = client.post(f"/v1/plans/{plan_id}/approve", json={})
        assert approved.status_code == 200, approved.text
        assert approved.json()["plan"]["status"] == "approved"


def test_amend_pending_plan_supersedes_pending_approval(env):
    with _client(ROOT) as client:
        created = client.post("/v1/plans", json=_plan_payload("R6-4 待批计划"))
        plan_id = created.json()["plan"]["plan_id"]
        submitted = client.post(f"/v1/plans/{plan_id}/submit")
        old_approval_id = submitted.json()["plan"]["approval_id"]
        amended = client.post(f"/v1/plans/{plan_id}/amend", json={"goal": "改过目标"})
        assert amended.status_code == 200, amended.text
        plan = amended.json()["plan"]
        assert plan["status"] == "pending_approval"
        # 待批的旧审批不是被"驳回"，而是被取代。
        old = client.get(f"/v1/approvals/{old_approval_id}").json()["approval"]
        assert old["status"] == "superseded"


# ── R6-7：同名例程确认两路 ──────────────────────────────────────────


def _routine_payload(name="晨间简报", **overrides):
    payload = {
        "name": name,
        "trigger_type": "schedule",
        "schedule": "0 9 * * *",
        "timezone": "Asia/Shanghai",
        "action_kind": "chat_message",
        "action_text": "早上好",
    }
    payload.update(overrides)
    return payload


def test_duplicate_routine_cancel_and_confirm(env):
    with _client(ROOT) as client:
        first = client.post("/v1/routines", json=_routine_payload())
        assert first.status_code == 201, first.text
        first_id = first.json()["routine"]["routine_id"]
        # 同名新建：409 + 确认信息，什么都没建。
        dup = client.post("/v1/routines", json=_routine_payload())
        assert dup.status_code == 409, dup.text
        detail = dup.json()["detail"]
        assert detail["code"] == "duplicate_routine_name"
        assert detail["message"] == "已有同名例程，是否仍要新建？"
        assert detail["existing_routine_id"] == first_id
        assert detail["existing_count"] == 1
        listing = client.get("/v1/routines").json()["routines"]
        assert len([r for r in listing if r["name"] == "晨间简报"]) == 1
        # 点确认：带 confirm_duplicate 再调一次，建第二条。
        second = client.post(
            "/v1/routines", json=_routine_payload(confirm_duplicate=True)
        )
        assert second.status_code == 201, second.text
        assert second.json()["routine"]["routine_id"] != first_id
        listing = client.get("/v1/routines").json()["routines"]
        same = [r for r in listing if r["name"] == "晨间简报"]
        assert len(same) == 2
        assert len({r["routine_id"] for r in same}) == 2
        # 两条并存，数据不丢：第一条仍在，触发器/动作原样。
        kept = next(r for r in same if r["routine_id"] == first_id)
        assert kept["trigger_type"] == "schedule"
        assert kept["action_kind"] == "chat_message"


def test_duplicate_routine_is_per_owner(env):
    with _client(ROOT) as client:
        created = client.post("/v1/routines", json=_routine_payload("同名不同人"))
        assert created.status_code == 201, created.text
    with _client(ROOT2) as client2:
        # 另一个账号同名不算冲突，直接 201。
        created2 = client2.post("/v1/routines", json=_routine_payload("同名不同人"))
        assert created2.status_code == 201, created2.text
