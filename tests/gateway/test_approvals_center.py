"""审批中心聚合面（/v1/approvals-center）测试。

覆盖：汇总计数（与 pending_approval_count 同一口径）、分组、
allow-once 委托、allow-always 落规则+批准、deny 拒绝、规则撤销
后不再命中、apply-rules 只动命中项、404/403/409、闸门只读聚合。
"""
from __future__ import annotations

import types
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals_center import build_router
from src.workflow.engine import WorkflowRuntime

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)
OTHER = GoalViewer(principal="mallory", subtree=("mallory",), is_root=False)
# 看得见 root（subtree 含 root）但不是 approver/owner：应得 403 而非 404。
READER = GoalViewer(principal="boss", subtree=("boss", "root"), is_root=False)


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow_center.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    holder = {"viewer": ROOT, "gate": None}
    app = FastAPI()
    app.include_router(
        build_router(
            lambda: holder["viewer"],
            rules_file=str(tmp_path / "rules.json"),
            gate_factory=lambda: holder["gate"],
        )
    )
    client = TestClient(app)
    yield {"store": store_module.get_workflow_store(), "client": client, "holder": holder}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _make(store, *, title="写文件确认", operation="把技能文件写入数据目录",
          kind="workflow", run_id="", targets=(), timeout=1800):
    return store.create_approval(
        run_id=run_id,
        step_id="",
        node_id="",
        def_id="adhoc",
        title=title,
        operation=operation,
        reason="",
        approvers=["root"],
        submitted_by="root",
        owner_account_id="root",
        timeout_seconds=timeout,
        kind=kind,
        action_text=operation,
        targets=list(targets),
    )


def _summary(client):
    res = client.get("/v1/approvals-center/summary")
    assert res.status_code == 200, res.text
    return res.json()


def _list(client):
    res = client.get("/v1/approvals-center")
    assert res.status_code == 200, res.text
    return res.json()


# ── 汇总计数 ────────────────────────────────────────────────

def test_summary_counts_share_pending_approval_count(env):
    store, client = env["store"], env["client"]
    _make(store, title="待批一")
    _make(store, title="待批二", timeout=60)  # 5 分钟内到期
    done = _make(store, title="已决")
    res = client.post(f"/v1/approvals-center/{done['approval_id']}/allow-once", json={})
    assert res.status_code == 200, res.text
    body = _summary(client)
    assert body["pending"] == 2
    assert body["by_status"]["pending"] == 2
    assert body["by_status"]["approved"] == 1
    assert body["by_kind"]["workflow"] == 3
    assert body["due_within_5m"] == 1
    assert body["overdue"] == 0
    assert body["rules"] == 0
    assert body["matched_pending"] == 0
    assert body["gate_pending"] == 0


# ── 分组 + _enrich 全部字段 ─────────────────────────────────

def test_list_groups_by_run_and_kind_with_enriched_fields(env):
    store, client = env["store"], env["client"]
    _make(store, title="甲", run_id="run_1")
    _make(store, title="乙", run_id="run_1")
    _make(store, title="丙", run_id="run_2", kind="action_card")
    body = _list(client)
    assert body["total"] == 3
    assert body["pending"] == 3
    keys = {(g["run_id"], g["kind"]) for g in body["groups"]}
    assert keys == {("run_1", "workflow"), ("run_2", "action_card")}
    counts = {(g["run_id"], g["kind"]): g["count"] for g in body["groups"]}
    assert counts[("run_1", "workflow")] == 2
    item = body["groups"][0]["approvals"][0]
    assert item["reversibility"]["category"] == "data_write"
    assert item["reversibility"]["level"] == "partially_reversible"
    assert "remaining_seconds" in item
    assert item["remaining_seconds"] is not None and item["remaining_seconds"] > 0
    assert "run" in item
    assert item["matched_rule"] is None
    assert item["can_decide"] is True
    assert item["origin"] == "workflow"


# ── 三档决定 ────────────────────────────────────────────────

def test_allow_once_delegates_to_runtime_decision(env):
    store, client = env["store"], env["client"]
    approval = _make(store)
    res = client.post(f"/v1/approvals-center/{approval['approval_id']}/allow-once", json={})
    assert res.status_code == 200, res.text
    assert res.json()["approval"]["status"] == "approved"
    assert store.get_approval(approval["approval_id"])["status"] == "approved"
    # 重复处置 409（与 approvals.py 一致）
    again = client.post(f"/v1/approvals-center/{approval['approval_id']}/allow-once", json={})
    assert again.status_code == 409


def test_deny_rejects(env):
    store, client = env["store"], env["client"]
    approval = _make(store)
    res = client.post(f"/v1/approvals-center/{approval['approval_id']}/deny", json={"comment": "不要"})
    assert res.status_code == 200, res.text
    assert res.json()["approval"]["status"] == "rejected"


def test_allow_always_creates_rule_and_approves(env):
    store, client = env["store"], env["client"]
    approval = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    res = client.post(f"/v1/approvals-center/{approval['approval_id']}/allow-always", json={})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["approval"]["status"] == "approved"
    assert body["rule_created"] is True
    rule = body["rule"]
    assert rule["kind"] == "workflow"
    assert rule["fingerprint"]
    assert rule["targets"] == ["/tmp/a.txt"]
    rules = client.get("/v1/approvals-center/rules").json()
    assert rules["count"] == 1
    assert rules["rules"][0]["rule_id"] == rule["rule_id"]


def test_allow_always_same_fingerprint_reuses_rule(env):
    store, client = env["store"], env["client"]
    first = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    client.post(f"/v1/approvals-center/{first['approval_id']}/allow-always", json={})
    second = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    res = client.post(f"/v1/approvals-center/{second['approval_id']}/allow-always", json={})
    assert res.status_code == 200, res.text
    assert res.json()["rule_created"] is False
    assert client.get("/v1/approvals-center/rules").json()["count"] == 1


# ── 命中标记 + 显式 apply-rules + 撤销 ─────────────────────

def test_matched_rule_flag_and_apply_rules_only_moves_matched(env):
    store, client = env["store"], env["client"]
    seed = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    client.post(f"/v1/approvals-center/{seed['approval_id']}/allow-always", json={})
    matched = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    other = _make(store, title="另一动作", operation="在桌面上点击按钮并打开窗口操作面板")
    body = _list(client)
    flat = [item for group in body["groups"] for item in group["approvals"]]
    by_id = {item["approval_id"]: item for item in flat}
    assert by_id[matched["approval_id"]]["matched_rule"] is not None
    assert by_id[other["approval_id"]]["matched_rule"] is None
    assert _summary(client)["matched_pending"] == 1
    res = client.post("/v1/approvals-center/apply-rules", json={})
    assert res.status_code == 200, res.text
    applied = res.json()
    assert applied["matched"] == 1
    assert applied["approved_ids"] == [matched["approval_id"]]
    assert store.get_approval(matched["approval_id"])["status"] == "approved"
    assert store.get_approval(other["approval_id"])["status"] == "pending"


def test_revoke_rule_then_no_match_and_apply_moves_nothing(env):
    store, client = env["store"], env["client"]
    seed = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    created = client.post(
        f"/v1/approvals-center/{seed['approval_id']}/allow-always", json={}
    ).json()
    rule_id = created["rule"]["rule_id"]
    res = client.delete(f"/v1/approvals-center/rules/{rule_id}")
    assert res.status_code == 200, res.text
    assert res.json()["count"] == 0
    assert client.get("/v1/approvals-center/rules").json()["count"] == 0
    nxt = _make(store, operation="把技能文件写入数据目录", targets=["/tmp/a.txt"])
    flat = [item for group in _list(client)["groups"] for item in group["approvals"]]
    assert [i for i in flat if i["approval_id"] == nxt["approval_id"]][0]["matched_rule"] is None
    applied = client.post("/v1/approvals-center/apply-rules", json={}).json()
    assert applied["matched"] == 0
    assert applied["approved_ids"] == []
    assert store.get_approval(nxt["approval_id"])["status"] == "pending"
    # 撤销不存在的规则 404
    assert client.delete(f"/v1/approvals-center/rules/{rule_id}").status_code == 404


def test_apply_rules_without_any_rule_is_noop(env):
    store, client = env["store"], env["client"]
    approval = _make(store)
    applied = client.post("/v1/approvals-center/apply-rules", json={}).json()
    assert applied == {"approved": [], "approved_ids": [], "skipped": [], "matched": 0}
    assert store.get_approval(approval["approval_id"])["status"] == "pending"


# ── 404 / 403 ───────────────────────────────────────────────

def test_unknown_id_is_404_and_other_account_is_404(env):
    store, client = env["store"], env["client"]
    assert client.post("/v1/approvals-center/ap_doesnotexist/allow-once", json={}).status_code == 404
    approval = _make(store)
    env["holder"]["viewer"] = OTHER
    try:
        assert client.get("/v1/approvals-center").json()["total"] == 0
        res = client.post(f"/v1/approvals-center/{approval['approval_id']}/allow-once", json={})
        assert res.status_code == 404
        assert res.json()["detail"]["code"] == "approval_not_found"
    finally:
        env["holder"]["viewer"] = ROOT


def test_visible_but_not_approver_is_403(env):
    store, client = env["store"], env["client"]
    approval = _make(store)
    env["holder"]["viewer"] = READER
    try:
        assert client.get("/v1/approvals-center").json()["total"] == 1
        res = client.post(f"/v1/approvals-center/{approval['approval_id']}/allow-once", json={})
        assert res.status_code == 403
        assert res.json()["detail"]["code"] == "not_an_approver"
        assert store.get_approval(approval["approval_id"])["status"] == "pending"
    finally:
        env["holder"]["viewer"] = ROOT


# ── 闸门只读聚合 ────────────────────────────────────────────

def _fake_gate():
    req = types.SimpleNamespace(
        id="apr_000000000001",
        subject="试跑放行",
        action="整理客户名单并发给客户",
        requester="bot-a",
        risk_level="LOW",
        status=types.SimpleNamespace(value="pending"),
        created_at=datetime.now(timezone.utc),
    )
    gate = types.SimpleNamespace(workflow=types.SimpleNamespace(pending=lambda: [req]))
    return gate


def test_gate_pending_aggregated_read_only(env):
    env["holder"]["gate"] = _fake_gate()
    client = env["client"]
    body = _list(client)
    flat = [item for group in body["groups"] for item in group["approvals"]]
    assert [item["approval_id"] for item in flat] == ["apr_000000000001"]
    assert flat[0]["origin"] == "gate"
    assert flat[0]["kind"] == "ai"
    assert flat[0]["can_decide"] is False
    assert _summary(client)["gate_pending"] == 1
    res = client.post("/v1/approvals-center/apr_000000000001/allow-once", json={})
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "gate_approval_not_decidable_here"
