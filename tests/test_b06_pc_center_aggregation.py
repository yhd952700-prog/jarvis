"""B-06 PC approval_requests 只读聚合进 approvals-center 负测。

通用单 Space 回填已落地（backend-five6 分片 D：写面按 bot 绑定
解析）。聚合判定 fail-closed：root（PC 唯一决定权威）全见；非 root
仅 space 绑单（含回填通用单）+ membership 命中可见；无绑定
NULL-space 单对非 root 默认不可见（owners 含默认账号也不泄漏）；
过期 pending 不聚合；中心不可决（409），决定仍
走 /api/v2/approval-requests 既有面，PC 账不双写。
"""
from __future__ import annotations

import types

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals_center import build_router as center_router
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.workflow.engine import WorkflowRuntime

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)
# owners 含默认账号 root 但非 root、非 Space 成员：泄漏负测主角。
BOSS = GoalViewer(principal="boss", subtree=("boss", "root"), is_root=False)
OTHER = GoalViewer(principal="mallory", subtree=("mallory",), is_root=False)
ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=False)


@pytest.fixture()
def pc_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(
        "src.gateway.ai_management.default_account_id", lambda: "root")
    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    store = CompanySpaceStore(str(db))
    company = store.create_company("Acme", owner="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.close()
    _reset_company_space_store()
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "pc.db")),
        agent_exists=lambda agent_id: True)
    holder = {"viewer": ROOT}
    app = FastAPI()
    app.include_router(center_router(
        lambda: holder["viewer"],
        rules_file=str(tmp_path / "rules.json"),
        pc_factory=lambda: svc))
    yield {"svc": svc, "holder": holder, "client": TestClient(app),
           "space_id": company["space_id"]}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    _reset_company_space_store()


def _pc_ids(client):
    body = client.get("/v1/approvals-center").json()
    return [i["approval_id"] for g in body["groups"] for i in g["approvals"]
            if i.get("origin") == "permission_center"]


def _seed(pc_env):
    svc, space_id = pc_env["svc"], pc_env["space_id"]
    bound = svc.create_approval_request(
        agent_id="bot-a", title="绑 Space 单", category="tool",
        action="send", resource="vault/entry/1", space_id=space_id)
    generic = svc.create_approval_request(
        agent_id="bot-a", title="通用单", category="tool", action="send")
    assert bound["space_id"] == space_id
    assert generic["space_id"] == space_id  # 写回填 bot-a 绑定 Space
    return bound, generic


def test_pc_aggregation_root_sees_all_nonroot_fail_closed(pc_env):
    bound, generic = _seed(pc_env)
    client, holder = pc_env["client"], pc_env["holder"]
    holder["viewer"] = ROOT
    assert sorted(_pc_ids(client)) == sorted(
        [bound["request_id"], generic["request_id"]])
    assert client.get("/v1/approvals-center/summary").json()["pc_pending"] == 2
    # 非成员（含 owners 含默认账号者）：绑单与通用单零泄漏。
    for viewer in (BOSS, OTHER):
        holder["viewer"] = viewer
        assert _pc_ids(client) == []
        assert client.get(
            "/v1/approvals-center/summary").json()["pc_pending"] == 0
    # 成员 alice：绑单+回填通用单可见，只读；非成员仍零泄漏（上）。
    holder["viewer"] = ALICE
    assert sorted(_pc_ids(client)) == sorted(
        [bound["request_id"], generic["request_id"]])
    body = client.get("/v1/approvals-center").json()
    item = [i for g in body["groups"] for i in g["approvals"]
            if i.get("origin") == "permission_center"][0]
    assert item["space_id"] == pc_env["space_id"]
    assert item["can_decide"] is False
    assert item["agent_id"] == "bot-a"


def test_pc_center_not_decidable_and_no_double_write(pc_env):
    bound, _generic = _seed(pc_env)
    client, holder = pc_env["client"], pc_env["holder"]
    holder["viewer"] = ROOT
    for verb in ("allow-once", "allow-always", "deny"):
        res = client.post(
            f"/v1/approvals-center/{bound['request_id']}/{verb}", json={})
        assert res.status_code == 409, (verb, res.text)
    rows = pc_env["svc"].list_approval_requests(status="pending")
    assert {r["request_id"] for r in rows} == {
        bound["request_id"], _generic["request_id"]}  # 状态未被中心改动
    # 既有决定面仍是唯一决定入口。
    decided = pc_env["svc"].decide_approval_request(
        bound["request_id"], True, decided_by="hughes")
    assert decided["status"] == "approved"
    assert _pc_ids(client) == [_generic["request_id"]]


def test_pc_expired_pending_not_aggregated(pc_env):
    svc = pc_env["svc"]
    row = svc.create_approval_request(
        agent_id="bot-a", title="过期单", category="tool", action="send",
        resource="vault/entry/2", space_id=pc_env["space_id"])
    # 直接改过期时间模拟存量过期 pending
    import sqlite3
    conn = sqlite3.connect(str(svc.store.db_path))
    conn.execute(
        "UPDATE approval_requests SET expires_at='2020-01-01T00:00:00+00:00'"
        " WHERE request_id=?", (row["request_id"],))
    conn.commit()
    conn.close()
    pc_env["holder"]["viewer"] = ROOT
    assert _pc_ids(pc_env["client"]) == []
    assert pc_env["client"].get(
        "/v1/approvals-center/summary").json()["pc_pending"] == 0
