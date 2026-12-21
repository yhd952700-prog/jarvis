"""B-06 apr Space 列与隔离负测（后端五家融合二批分片 B）。

覆盖：
1. 迁移只加列：老库（无 space_id 列）旧行保留、space_id=NULL
   （global_legacy），Space 作用域读默认不可见、不删行；
2. 写入带 Space：显式 space_id 落盘+重启恢复；未显式时服务端按
   requester 的 bot 绑定解析（resolve_bot_space），解析不到为 NULL
   不假装归属；
3. 读取/决定按 Space fail-closed：跨 Space get/status/pending/
   approve/reject 全拒且状态不变，同 Space 正常；
4. 网关判定面：gate-approvals 列表/详情/决定与 approvals-center
   只读聚合叠加 membership——账号可见但非该 Space 成员一律
   不可见（404/列表泄漏零），成员正常。
"""
from __future__ import annotations

import sqlite3
import types
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.ai.probation as probation_module
import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.ai.approval import ApprovalWorkflow
from src.ai.probation import ProbationGate
from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals_center import build_router as center_router
from src.gateway.gate_approvals import build_router as gate_router
from src.workflow.engine import WorkflowRuntime

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)
# 账号子树含 root（账号口径可见）但不是 Space 成员：跨 Space 负测主角。
BOSS = GoalViewer(principal="boss", subtree=("boss", "root"), is_root=True)
OTHER = GoalViewer(principal="mallory", subtree=("mallory",), is_root=False)
ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=False)


class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.fixture()
def space_env(tmp_path, monkeypatch):
    """真实 CompanySpaceStore：root 建公司（owner membership），bot-a 绑定。"""
    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    store = CompanySpaceStore(str(db))
    company = store.create_company("Acme", owner="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.close()
    _reset_company_space_store()
    yield {"space_id": company["space_id"], "company_id": company["company_id"]}
    _reset_company_space_store()


def _wf(tmp_path):
    return ApprovalWorkflow(
        audit_store=_AuditStub(), persist_path=tmp_path / "ledger.db")


# ── 1. 旧表迁入单账 + 旧行 global_legacy ─────────────────────────

def test_migration_adds_space_column_legacy_row_kept_invisible_scoped(tmp_path):
    path = tmp_path / "ledger.db"
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE ai_gate_approvals ("
        "approval_id TEXT PRIMARY KEY, subject TEXT NOT NULL DEFAULT '',"
        "action TEXT NOT NULL DEFAULT '', requester TEXT NOT NULL DEFAULT '',"
        "risk_level TEXT NOT NULL DEFAULT 'LOW',"
        "status TEXT NOT NULL DEFAULT 'pending',"
        "created_at TEXT NOT NULL DEFAULT '', decided_at TEXT,"
        "decided_by TEXT, reason TEXT)")
    conn.execute(
        "INSERT INTO ai_gate_approvals VALUES"
        "('apr_legacy00001','旧单','act','bot-old','HIGH','pending',"
        "'2026-12-01T00:00:00+00:00',NULL,NULL,NULL)")
    conn.commit()
    conn.close()

    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    # B21 single ledger: legacy table migrated + dropped; the row
    # lives in workflow_approvals (kind='ai_gate'), space '' =
    # global_legacy, never guessed.
    tables = {r[0] for r in sqlite3.connect(str(path)).execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "ai_gate_approvals" not in tables
    rows = sqlite3.connect(str(path)).execute(
        "SELECT approval_id, space_id FROM workflow_approvals"
        " WHERE kind='ai_gate'").fetchall()
    assert rows == [("apr_legacy00001", "")]
    # Space 作用域读默认不可见；无作用域内部读仍在（处置面保留）。
    assert wf.pending(space_id="sp-any") == []
    assert wf.get_request("apr_legacy00001", space_id="sp-any") is None
    assert wf.status("apr_legacy00001", space_id="sp-any") is None
    assert [r.id for r in wf.pending()] == ["apr_legacy00001"]
    # 跨作用域决定拒且状态不变。
    assert wf.approve("apr_legacy00001", "root", space_id="sp-any") is None
    assert wf.status("apr_legacy00001") == "pending"


# ── 2. 写入带 Space ────────────────────────────────────────────

def test_submit_explicit_space_persisted_and_reloaded(tmp_path):
    wf = _wf(tmp_path)
    req = wf.submit(subject="s", action="a", requester="bot-x",
                    space_id="sp-explicit")
    assert req.space_id == "sp-explicit"
    assert req.to_dict()["space_id"] == "sp-explicit"
    row = sqlite3.connect(str(tmp_path / "ledger.db")).execute(
        "SELECT space_id FROM workflow_approvals WHERE approval_id=?",
        (req.id,)).fetchone()
    assert row == ("sp-explicit",)
    wf2 = _wf(tmp_path)
    assert wf2.get_request(req.id).space_id == "sp-explicit"


def test_submit_resolves_space_from_bot_binding(tmp_path, space_env):
    wf = _wf(tmp_path)
    req = wf.submit(subject="s", action="a", requester="bot-a")
    assert req.space_id == space_env["space_id"]
    unbound = wf.submit(subject="s", action="a", requester="bot-unbound")
    assert unbound.space_id is None  # 解析不到不假装归属


# ── 3. 读取/决定按 Space fail-closed ───────────────────────────

def test_cross_space_read_and_decide_denied(tmp_path):
    wf = _wf(tmp_path)
    req = wf.submit(subject="s", action="a", requester="bot-a",
                    space_id="sp-a")
    assert wf.pending(space_id="sp-b") == []
    assert [r.id for r in wf.pending(space_id="sp-a")] == [req.id]
    assert wf.get_request(req.id, space_id="sp-b") is None
    assert wf.status(req.id, space_id="sp-b") is None
    assert wf.approve(req.id, "mallory", space_id="sp-b") is None
    assert wf.reject(req.id, "mallory", space_id="sp-b") is None
    assert wf.status(req.id) == "pending"  # 跨 Space 决定零生效
    decided = wf.approve(req.id, "root", space_id="sp-a")
    assert decided is not None and decided.status.value == "approved"


# ── 4. 网关判定面 membership 叠加 ──────────────────────────────

class _EmptyManager:
    def _store(self):
        return types.SimpleNamespace(list_employees=lambda: [])

    def _visible_employee(self, name, viewer):
        return None

    def _employee_writable(self, emp, viewer):
        return False


@pytest.fixture()
def gate_env(tmp_path, monkeypatch, space_env):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(
        "src.gateway.ai_management.default_account_id", lambda: "root")
    wf = ApprovalWorkflow(audit_store=_AuditStub(),
                          persist_path=tmp_path / "ledger.db")
    gate = ProbationGate(workflow=wf)
    monkeypatch.setattr(probation_module, "_default_gate", gate)
    holder = {"viewer": ROOT}
    app = FastAPI()
    app.include_router(gate_router(
        viewer_dependency=lambda: holder["viewer"],
        manager_factory=lambda: _EmptyManager()))
    return {"wf": wf, "holder": holder, "client": TestClient(app),
            "space_id": space_env["space_id"]}


def test_gate_approvals_cross_space_member_gate(gate_env):
    req = gate_env["wf"].submit(subject="Bot 动作审批：bot-a", action="act",
                                 requester="bot-a")
    assert req.space_id == gate_env["space_id"]
    client, holder = gate_env["client"], gate_env["holder"]
    # BOSS 账号子树含 root（旧口径可见）但非 Space 成员：全拒。
    holder["viewer"] = BOSS
    assert client.get("/v1/gate-approvals").json()["pending"] == 0
    assert client.get(f"/v1/gate-approvals/{req.id}").status_code == 404
    res = client.post(f"/v1/gate-approvals/{req.id}/approve", json={})
    assert res.status_code == 404, res.text
    assert gate_env["wf"].status(req.id) == "pending"
    holder["viewer"] = OTHER
    assert client.get("/v1/gate-approvals").json()["pending"] == 0
    # 成员 alice（Space owner，非默认账号）：可见可批，带 space_id。
    holder["viewer"] = ALICE
    listing = client.get("/v1/gate-approvals").json()
    assert listing["pending"] == 1
    assert listing["approvals"][0]["space_id"] == gate_env["space_id"]
    res = client.post(f"/v1/gate-approvals/{req.id}/approve", json={})
    assert res.status_code == 200, res.text
    assert gate_env["wf"].status(req.id) == "approved"


@pytest.fixture()
def center_env(tmp_path, monkeypatch, space_env):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(
        "src.gateway.ai_management.default_account_id", lambda: "root")
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    wf = ApprovalWorkflow(audit_store=_AuditStub(),
                          persist_path=tmp_path / "ledger.db")
    gate = ProbationGate(workflow=wf)
    holder = {"viewer": ROOT}
    app = FastAPI()
    app.include_router(center_router(
        lambda: holder["viewer"],
        rules_file=str(tmp_path / "rules.json"),
        gate_factory=lambda: gate))
    yield {"wf": wf, "holder": holder, "client": TestClient(app),
           "space_id": space_env["space_id"]}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _center_gate_ids(client):
    body = client.get("/v1/approvals-center").json()
    return [i["approval_id"] for g in body["groups"] for i in g["approvals"]
            if i.get("origin") == "gate"]


def test_center_aggregation_cross_space_no_leak(center_env):
    req = center_env["wf"].submit(subject="s", action="a", requester="bot-a")
    assert req.space_id == center_env["space_id"]
    client, holder = center_env["client"], center_env["holder"]
    # BOSS owners 含默认账号 root（旧聚合口径全见）但非成员：零泄漏。
    holder["viewer"] = BOSS
    assert _center_gate_ids(client) == []
    summary = client.get("/v1/approvals-center/summary").json()
    assert summary["gate_pending"] == 0
    holder["viewer"] = OTHER
    assert _center_gate_ids(client) == []
    # 成员 alice：聚合可见且带 space_id，仍只读不可决（409）。
    holder["viewer"] = ALICE
    assert _center_gate_ids(client) == [req.id]
    body = client.get("/v1/approvals-center").json()
    item = [i for g in body["groups"] for i in g["approvals"]][0]
    assert item["space_id"] == center_env["space_id"]
    assert item["can_decide"] is False
    res = client.post(f"/v1/approvals-center/{req.id}/allow-once", json={})
    assert res.status_code == 409, res.text
    assert center_env["wf"].status(req.id) == "pending"
