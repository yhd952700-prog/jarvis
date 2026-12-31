"""Owner recheck 真缺陷回归：自批/挤占/未读/过期/approver 可见性/
ai_gate·host_command can_decide/_task_count 校验。"""
from __future__ import annotations

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import build_router as build_approvals_router
from src.gateway.approvals_center import build_router as build_center_router
from src.workflow.engine import WorkflowRuntime

BOSS = GoalViewer(principal="boss", subtree=("boss",), is_root=False)
ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=False)
ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a_state.json"))
    monkeypatch.setenv(
        "JARVIS_COMPANY_SPACE_DB", str(tmp_path / "company_space.db"))
    import src.company_space.store as space_store_module

    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    space_store_module._reset_company_space_store()
    runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    holder = {"viewer": BOSS}
    app = FastAPI()
    app.include_router(build_approvals_router(lambda: holder["viewer"]))
    app.include_router(build_center_router(
        lambda: holder["viewer"],
        rules_file=str(tmp_path / "rules.json")))
    client = TestClient(app)
    yield {
        "store": store_module.get_workflow_store(),
        "client": client,
        "holder": holder,
        "tmp_path": tmp_path,
    }
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    space_store_module._reset_company_space_store()


def _make(store, *, owner="alice", approvers=("boss",), kind="workflow",
          space_id="", timeout=1800, title="待批"):
    return store.create_approval(
        run_id="", step_id="", node_id="", def_id="adhoc",
        title=title, operation="op", reason="",
        approvers=list(approvers), submitted_by=owner,
        owner_account_id=owner, timeout_seconds=timeout,
        kind=kind, action_text="op", targets=[],
        space_id=space_id)


def _set_created(env, approval_id, created_at):
    conn = sqlite3.connect(str(env["tmp_path"] / "workflow.db"))
    conn.execute(
        "UPDATE workflow_approvals SET created_at=? WHERE approval_id=?",
        (created_at, approval_id))
    conn.commit()
    conn.close()

def _expire(env, approval_id):
    """Negative timeouts are refused fail-closed (ttl_value); simulate
    an elapsed approval by backdating its stored expires_at."""
    conn = sqlite3.connect(str(env["tmp_path"] / "workflow.db"))
    conn.execute(
        "UPDATE workflow_approvals SET expires_at=? WHERE approval_id=?",
        (1.0, approval_id))
    conn.commit()
    conn.close()


# 1+5: approvers 非空为唯一权威；approver 可见性 OR（owner 或 approver）

def test_approver_visible_and_owner_cannot_self_approve(env):
    store, client = env["store"], env["client"]
    approval = _make(store)  # owner=alice, approvers=[boss]
    aid = approval["approval_id"]
    # approver（非 owner、subtree 不含 owner）可见、可决、计数含它
    body = client.get("/v1/approvals-center").json()
    assert body["total"] == 1
    assert body["pending"] == 1
    flat = [i for g in body["groups"] for i in g["approvals"]]
    assert flat[0]["can_decide"] is True
    detail = client.get(f"/v1/approvals/{aid}").json()["approval"]
    assert detail["can_decide"] is True
    # owner 不在 approvers 名单：可见但不能自批（两面一致 403）
    env["holder"]["viewer"] = ALICE
    detail = client.get(f"/v1/approvals/{aid}").json()["approval"]
    assert detail["can_decide"] is False
    res = client.post(f"/v1/approvals/{aid}/approve", json={})
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "not_an_approver"
    res = client.post(f"/v1/approvals-center/{aid}/allow-once", json={})
    assert res.status_code == 403
    assert store.get_approval(aid)["status"] == "pending"
    # approver 本人可决
    env["holder"]["viewer"] = BOSS
    res = client.post(f"/v1/approvals-center/{aid}/allow-once", json={})
    assert res.status_code == 200, res.text
    assert store.get_approval(aid)["status"] == "approved"


def test_empty_approvers_owner_fallback(env):
    store, client = env["store"], env["client"]
    approval = _make(store, owner="alice", approvers=())
    env["holder"]["viewer"] = ALICE
    detail = client.get(
        f"/v1/approvals/{approval['approval_id']}").json()["approval"]
    assert detail["can_decide"] is True
    res = client.post(
        f"/v1/approvals/{approval['approval_id']}/approve", json={})
    assert res.status_code == 200, res.text


# 2+4: 先 limit 后 Space 过滤挤占；pending 与 by_status 同口径；过期排除

def test_count_and_list_not_crowded_out_by_cross_space(env):
    store, client = env["store"], env["client"]
    visible = _make(store, owner="boss", approvers=("boss",), title="可见")
    _set_created(env, visible["approval_id"], 1000.0)
    for idx in range(205):
        row = _make(store, owner="boss", approvers=("boss",),
                    space_id="space-b", title=f"跨Space{idx}")
        _set_created(env, row["approval_id"], 2000.0 + idx)
    summary = client.get("/v1/approvals/summary").json()
    assert summary["pending"] == 1
    assert summary["by_status"]["pending"] == 1
    center = client.get("/v1/approvals-center/summary").json()
    assert center["pending"] == 1
    assert center["by_status"]["pending"] == 1
    listing = client.get("/v1/approvals", params={"limit": 1}).json()
    assert [a["approval_id"] for a in listing["approvals"]] == [
        visible["approval_id"]]
    center_list = client.get(
        "/v1/approvals-center", params={"limit": 1}).json()
    flat = [i for g in center_list["groups"] for i in g["approvals"]]
    assert [i["approval_id"] for i in flat] == [visible["approval_id"]]


def test_expired_pending_excluded_from_counts(env):
    store, client = env["store"], env["client"]
    expired = _make(store, owner="boss", approvers=("boss",), timeout=10)
    _expire(env, expired["approval_id"])
    _make(store, owner="boss", approvers=("boss",))
    summary = client.get("/v1/approvals/summary").json()
    assert summary["pending"] == 1
    assert summary["by_status"]["pending"] == 1
    assert summary["by_status"]["expired"] == 1
    assert summary["overdue"] == 1
    center = client.get("/v1/approvals-center/summary").json()
    assert center["pending"] == 1
    assert center["by_status"]["pending"] == 1
    assert center["by_status"]["expired"] == 1


# 4: 审计前预检过期——决定/处置过期单 409 且不写决定审计、不建规则

def test_expired_decide_and_dispose_prechecked_before_audit(env, monkeypatch):
    store, client = env["store"], env["client"]
    approval = _make(store, owner="boss", approvers=("boss",), timeout=10)
    _expire(env, approval["approval_id"])
    aid = approval["approval_id"]
    audits = []

    def _fake_audit(action, **kwargs):
        audits.append(action)
        return {"ok": True, "receipt": None, "error": ""}

    monkeypatch.setattr(engine_module, "_audit", _fake_audit)
    detail = client.get(f"/v1/approvals/{aid}").json()["approval"]
    assert detail["can_decide"] is False
    res = client.post(f"/v1/approvals/{aid}/approve", json={})
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "approval_expired"
    res = client.post(f"/v1/approvals-center/{aid}/allow-always", json={})
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "approval_expired"
    assert client.get("/v1/approvals-center/rules").json()["count"] == 0
    res = client.delete(f"/v1/approvals/{aid}")
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "approval_expired"
    assert store.get_approval(aid) is not None
    assert audits == []


# 6: ai_gate / host_command can_decide 恒 False，决定面 409 不直批

@pytest.mark.parametrize("kind,code", [
    ("ai_gate", "gate_approval_not_decidable_here"),
    ("host_command", "host_approval_not_decidable_here"),
])
def test_special_kinds_not_decidable_here(env, kind, code):
    store, client = env["store"], env["client"]
    approval = _make(store, owner="boss", approvers=("boss",), kind=kind)
    aid = approval["approval_id"]
    detail = client.get(f"/v1/approvals/{aid}").json()["approval"]
    assert detail["can_decide"] is False
    body = client.get("/v1/approvals-center").json()
    flat = [i for g in body["groups"] for i in g["approvals"]]
    assert flat[0]["can_decide"] is False
    res = client.post(f"/v1/approvals/{aid}/approve", json={})
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == code
    res = client.post(f"/v1/approvals-center/{aid}/allow-always", json={})
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == code
    assert client.get("/v1/approvals-center/rules").json()["count"] == 0
    assert store.get_approval(aid)["status"] == "pending"


# 3: 未读损坏抛错标 null；无主通知只归 root；ack-all 只本人

def test_ownerless_notices_only_root_and_ack_all_only_own(env):
    from src.gateway import a2a

    a2a.push_notice("done", "甲", "x", owner="alice")
    a2a.push_notice("done", "根", "x", owner="root")
    a2a.push_notice("done", "无主", "x", owner="")
    assert [n["title"] for n in a2a.list_notices("alice")] == ["甲"]
    root_titles = {n["title"] for n in a2a.list_notices("root", is_root=True)}
    assert root_titles == {"根", "无主"}
    assert a2a.ack_all_notices("alice") == 1
    assert a2a.ack_all_notices("root", is_root=True) == 2
    # root 的 ack-all 不得顺手确认 alice 的（已 ack 的不重复计）
    a2a.push_notice("done", "甲二", "x", owner="alice")
    assert a2a.ack_all_notices("root", is_root=True) == 0
    assert [n["acked"] for n in a2a.list_notices("alice")
            if n["title"] == "甲二"] == [False]


def test_corrupt_notice_state_raises_and_summary_null(env):
    from src.gateway import a2a
    from src.gateway.owner_summary import owner_summary

    (env["tmp_path"] / "a2a_state.json").write_text(
        "{not json", encoding="utf-8")
    with pytest.raises(Exception):
        a2a.list_notices("boss", only_unacked=True)

    class _Ledger:
        def list_tasks(self, **kwargs):
            return {"total": 0}

    result = owner_summary(BOSS, ledger=_Ledger())
    assert result["counts"]["unread_notifications"] is None
    assert result["available"] is False
    assert result["sources"]["unread_notifications"]["available"] is False


# 7: _task_count total 校验——缺失/非 int/负数标故障，不装 0

@pytest.mark.parametrize("total", [None, -1, 1.5, True, "3"])
def test_task_count_rejects_bad_total(env, total):
    from src.gateway.owner_summary import _task_count, owner_summary

    class _Ledger:
        def list_tasks(self, **kwargs):
            return {} if total is None else {"total": total}

    with pytest.raises(Exception):
        _task_count(_Ledger(), "failed", ["boss"], None)
    result = owner_summary(BOSS, ledger=_Ledger())
    assert result["counts"]["failed_tasks"] is None
    assert result["available"] is False
