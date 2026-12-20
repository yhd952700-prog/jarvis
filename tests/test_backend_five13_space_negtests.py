"""后端融合第十三批分片 A：Space 负测扩面（审批三面祖先绕门）。

新面（避十二批知识/记忆、十一批 automation/routines/reminders、
十批 inbox/meetings/tasks、九批 connector/usage）：审批判定曾把
账号子树 owners 整棵传给 membership 判定——非 root 祖先账号
（manager）本人非 Space 成员，却借下属 alice 的 membership 看见
甲 Space 的 workflow 审批 / gate 审批 / PC 聚合单，列表、单查、
summary/角标计数全泄漏。space-tighten 口径：非 root 只认本人
membership，子树命中不放行；root/standalone 既有口径不回退；
中性 404/不可见且零副作用。真实 CompanySpaceStore / workflow
store / ApprovalWorkflow / PC service / HTTP，无业务 Mock。
"""
from __future__ import annotations

import types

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
from src.gateway.approvals import build_router as approvals_router
from src.gateway.approvals_center import build_router as center_router
from src.gateway.gate_approvals import build_router as gate_router
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.workflow.engine import WorkflowRuntime

ROOT = GoalViewer(principal="boss", subtree=("boss", "manager", "alice"),
                  is_root=True)
# 祖先非成员：子树含甲 Space owner alice，本人无 membership。
MANAGER = GoalViewer(principal="manager", subtree=("manager", "alice"),
                     is_root=False)
ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=False)
OTHER = GoalViewer(principal="mallory", subtree=("mallory",), is_root=False)


class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


class _EmptyManager:
    def _store(self):
        return types.SimpleNamespace(list_employees=lambda: [])

    def _visible_employee(self, name, viewer):
        return None

    def _employee_writable(self, emp, viewer):
        return False


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(
        "src.gateway.ai_management.default_account_id", lambda: "root")
    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    store = CompanySpaceStore(str(db))
    company = store.create_company("公司A", owner="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.close()
    _reset_company_space_store()
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    wf = ApprovalWorkflow(audit_store=_AuditStub(),
                          persist_path=tmp_path / "ledger.db")
    gate = ProbationGate(workflow=wf)
    monkeypatch.setattr(probation_module, "_default_gate", gate)
    pc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "pc.db")),
        agent_exists=lambda agent_id: True)
    holder = {"viewer": ROOT}
    app = FastAPI()
    app.include_router(approvals_router(lambda: holder["viewer"]))
    app.include_router(center_router(
        lambda: holder["viewer"], rules_file=str(tmp_path / "rules.json"),
        gate_factory=lambda: gate, pc_factory=lambda: pc))
    app.include_router(gate_router(
        viewer_dependency=lambda: holder["viewer"],
        manager_factory=lambda: _EmptyManager()))
    yield {"wf": wf, "pc": pc, "holder": holder,
           "client": TestClient(app), "space_id": company["space_id"]}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    _reset_company_space_store()


def _center_ids(client, origin):
    body = client.get("/v1/approvals-center").json()
    return [i["approval_id"] for g in body["groups"] for i in g["approvals"]
            if i.get("origin") == origin]


# ------------------------------------------------------- workflow approvals
def test_workflow_approval_ancestor_without_membership_denied(env):
    approval = store_module.get_workflow_store().create_approval(
        run_id="", step_id="", node_id="", def_id="",
        title="甲公司机密审批", operation="send", reason="r",
        approvers=["manager"], submitted_by="alice",
        owner_account_id="alice", timeout_seconds=3600,
        space_id=env["space_id"])
    aid = approval["approval_id"]
    c, holder = env["client"], env["holder"]
    # manager 是 approver 且祖先子树含 owner alice，但非成员：
    # 列表/summary 计数/单查/决定全拒，中性 404 零副作用。
    holder["viewer"] = MANAGER
    r = c.get("/v1/approvals")
    assert "甲公司机密审批" not in r.text, r.text
    assert c.get("/v1/approvals/summary").json()["pending"] == 0
    assert c.get(f"/v1/approvals/{aid}").status_code == 404
    assert c.post(f"/v1/approvals/{aid}/approve",
                  json={}).status_code == 404
    assert store_module.get_workflow_store().get_approval(
        aid)["status"] == "pending"
    # 中心面同口径：manager 聚合不见、计数不泄漏。
    assert aid not in _center_ids(c, "workflow")
    assert "甲公司机密审批" not in c.get("/v1/approvals-center").text
    # 正对照：alice 成员可见；boss root 既有全见口径不回退。
    holder["viewer"] = ALICE
    assert "甲公司机密审批" in c.get("/v1/approvals").text
    assert c.get("/v1/approvals/summary").json()["pending"] == 1
    holder["viewer"] = ROOT
    assert "甲公司机密审批" in c.get("/v1/approvals").text


# ------------------------------------------------------------ gate approvals
def test_gate_approval_ancestor_without_membership_denied(env):
    req = env["wf"].submit(subject="甲公司闸门机密", action="act",
                           requester="bot-a")
    assert req.space_id == env["space_id"]
    c, holder = env["client"], env["holder"]
    holder["viewer"] = MANAGER
    listing = c.get("/v1/gate-approvals").json()
    assert listing["pending"] == 0, listing
    assert "甲公司闸门机密" not in c.get("/v1/gate-approvals").text
    assert c.get(f"/v1/gate-approvals/{req.id}").status_code == 404
    assert c.post(f"/v1/gate-approvals/{req.id}/approve",
                  json={}).status_code == 404
    assert env["wf"].status(req.id) == "pending"
    # 中心 gate 腿同口径。
    assert _center_ids(c, "gate") == []
    assert c.get("/v1/approvals-center/summary").json()["gate_pending"] == 0
    # 正对照：alice 成员可见可批。
    holder["viewer"] = ALICE
    assert c.get("/v1/gate-approvals").json()["pending"] == 1
    assert _center_ids(c, "gate") == [req.id]


# ------------------------------------------------------- PC center aggregate
def test_pc_aggregate_ancestor_without_membership_denied(env):
    bound = env["pc"].create_approval_request(
        agent_id="bot-a", title="甲公司PC机密", category="tool",
        action="send", resource="vault/entry/1", space_id=env["space_id"])
    c, holder = env["client"], env["holder"]
    holder["viewer"] = MANAGER
    assert _center_ids(c, "permission_center") == []
    assert "甲公司PC机密" not in c.get("/v1/approvals-center").text
    assert c.get("/v1/approvals-center/summary").json()["pc_pending"] == 0
    holder["viewer"] = OTHER
    assert _center_ids(c, "permission_center") == []
    # 正对照：alice 成员可见；boss root 全见口径不回退。
    holder["viewer"] = ALICE
    assert _center_ids(c, "permission_center") == [bound["request_id"]]
    holder["viewer"] = ROOT
    assert _center_ids(c, "permission_center") == [bound["request_id"]]
    assert c.get("/v1/approvals-center/summary").json()["pc_pending"] == 1
