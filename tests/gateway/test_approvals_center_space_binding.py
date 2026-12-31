"""allow-always 作用域绑定（止血线2 / 审计优先2）。

指纹含 Space / agent / 金额上限：跨 Space 同动作同目标不命中、
不自动批准；跨 agent 不命中；超金额上限不命中；无作用域字段的
存量旧规则 fail-closed 永不命中；保留边界创建/命中双排除不变。
"""
from __future__ import annotations

import hashlib
import json
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals_center import approval_fingerprint, build_router
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import WorkflowStore

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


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
    rules_file = tmp_path / "rules.json"
    app = FastAPI()
    app.include_router(
        build_router(lambda: ROOT, rules_file=str(rules_file))
    )
    yield {
        "store": store_module.get_workflow_store(),
        "client": TestClient(app),
        "rules_file": rules_file,
    }
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _make(store, *, space_id="", agent_id="", amount=None,
          operation="write_report", targets=("/tmp/report.txt",),
          submitted_by="root", proposer=""):
    return store.create_approval(
        run_id="",
        step_id="",
        node_id="",
        def_id="adhoc",
        title="写报告确认",
        operation=operation,
        reason="",
        approvers=["root"],
        submitted_by=submitted_by,
        owner_account_id="root",
        timeout_seconds=1800,
        kind="workflow",
        proposer=proposer,
        action_text=operation,
        targets=list(targets),
        space_id=space_id,
        agent_id=agent_id,
        amount=amount,
    )


def _allow_always(client, approval):
    res = client.post(
        f"/v1/approvals-center/{approval['approval_id']}/allow-always", json={}
    )
    assert res.status_code == 200, res.text
    return res.json()


def _matched(client, approval_id):
    body = client.get("/v1/approvals-center").json()
    for group in body["groups"]:
        for item in group["approvals"]:
            if item["approval_id"] == approval_id:
                return item["matched_rule"]
    raise AssertionError(f"approval {approval_id} not in pending list")


def _apply(client):
    res = client.post("/v1/approvals-center/apply-rules", json={})
    assert res.status_code == 200, res.text
    return res.json()


# ── Space 绑定 ───────────────────────────────────────────────

def test_cross_space_same_fingerprint_never_auto_approved(env):
    store, client = env["store"], env["client"]
    source = _make(store, space_id="space_a", agent_id="agent_1")
    body = _allow_always(client, source)
    assert body["rule"]["space_id"] == "space_a"
    assert body["rule"]["agent_id"] == "agent_1"
    assert body["rule"]["amount_cap"] is None

    same_space = _make(store, space_id="space_a", agent_id="agent_1")
    other_space = _make(store, space_id="space_b", agent_id="agent_1")
    unscoped = _make(store, space_id="", agent_id="agent_1")

    assert _matched(client, same_space["approval_id"]) is not None
    assert _matched(client, other_space["approval_id"]) is None
    assert _matched(client, unscoped["approval_id"]) is None

    applied = _apply(client)
    assert applied["approved_ids"] == [same_space["approval_id"]]
    assert store.get_approval(other_space["approval_id"])["status"] == "pending"
    assert store.get_approval(unscoped["approval_id"])["status"] == "pending"


def test_cross_agent_same_space_not_matched(env):
    store, client = env["store"], env["client"]
    _allow_always(client, _make(store, space_id="space_a", agent_id="agent_1"))
    other_agent = _make(store, space_id="space_a", agent_id="agent_2")
    assert _matched(client, other_agent["approval_id"]) is None
    assert _apply(client)["approved_ids"] == []
    assert store.get_approval(other_agent["approval_id"])["status"] == "pending"


def test_agent_fallback_proposer_binds_legacy_approvals(env):
    # 无显式 agent_id 的存量式审批以 proposer 绑定，不全员同桶。
    store, client = env["store"], env["client"]
    _allow_always(client, _make(store, space_id="space_a", proposer="bot_x"))
    same = _make(store, space_id="space_a", proposer="bot_x")
    other = _make(store, space_id="space_a", proposer="bot_y")
    assert _matched(client, same["approval_id"]) is not None
    assert _matched(client, other["approval_id"]) is None


# ── 金额上限 ─────────────────────────────────────────────────

def test_amount_cap_bounds_matching(env):
    store, client = env["store"], env["client"]
    body = _allow_always(
        client, _make(store, space_id="space_a", agent_id="agent_1", amount=100)
    )
    assert body["rule"]["amount_cap"] == 100.0

    under = _make(store, space_id="space_a", agent_id="agent_1", amount=50)
    at_cap = _make(store, space_id="space_a", agent_id="agent_1", amount=100)
    over = _make(store, space_id="space_a", agent_id="agent_1", amount=150)
    no_amount = _make(store, space_id="space_a", agent_id="agent_1", amount=None)

    assert _matched(client, under["approval_id"]) is not None
    assert _matched(client, at_cap["approval_id"]) is not None
    assert _matched(client, over["approval_id"]) is None
    assert _matched(client, no_amount["approval_id"]) is None

    applied = _apply(client)
    assert set(applied["approved_ids"]) == {
        under["approval_id"], at_cap["approval_id"]
    }
    assert store.get_approval(over["approval_id"])["status"] == "pending"
    assert store.get_approval(no_amount["approval_id"])["status"] == "pending"


def test_amountless_rule_never_matches_amount_bearing(env):
    store, client = env["store"], env["client"]
    _allow_always(client, _make(store, space_id="space_a", agent_id="agent_1"))
    bearing = _make(store, space_id="space_a", agent_id="agent_1", amount=10)
    assert _matched(client, bearing["approval_id"]) is None
    assert _apply(client)["approved_ids"] == []


# ── 存量旧规则 fail-closed ───────────────────────────────────

def test_legacy_unscoped_rule_never_matches(env):
    store, client = env["store"], env["client"]
    approval = _make(store, space_id="space_a", agent_id="agent_1")
    record = store.get_approval(approval["approval_id"])
    # 旧指纹公式（无 Space/agent/上限）+ 无作用域字段的存量规则。
    legacy_canonical = {
        "kind": record["kind"],
        "operation": record["operation"],
        "action_text": record["action_text"],
        "targets": sorted(record["targets"]),
    }
    legacy_fingerprint = hashlib.sha256(
        json.dumps(legacy_canonical, ensure_ascii=False, sort_keys=True)
        .encode("utf-8")
    ).hexdigest()
    rule = {
        "rule_id": "rule_legacy",
        "kind": record["kind"],
        "fingerprint": legacy_fingerprint,
        "operation": record["operation"],
        "action_text": record["action_text"],
        "targets": sorted(record["targets"]),
        "title": record["title"],
        "created_by": "root",
        "created_at": 0,
        "source_approval_id": approval["approval_id"],
    }
    env["rules_file"].write_text(
        json.dumps({"version": 1, "rules": [rule]}), encoding="utf-8"
    )
    assert _matched(client, approval["approval_id"]) is None
    assert _apply(client)["approved_ids"] == []
    assert store.get_approval(approval["approval_id"])["status"] == "pending"


# ── 保留边界双排除（带作用域亦然）────────────────────────────

@pytest.mark.parametrize(
    "operation", ["payment", "purchase", "contract", "spending", "credential"]
)
def test_reserved_allow_always_forbidden_with_scope(env, operation):
    store, client = env["store"], env["client"]
    approval = _make(
        store, space_id="space_a", agent_id="agent_1", amount=10,
        operation=operation,
    )
    res = client.post(
        f"/v1/approvals-center/{approval['approval_id']}/allow-always", json={}
    )
    assert res.status_code == 403, res.text
    assert store.get_approval(approval["approval_id"])["status"] == "pending"
    assert client.get("/v1/approvals-center/rules").json()["count"] == 0


def test_preseeded_reserved_scoped_rule_never_matches(env):
    store, client = env["store"], env["client"]
    approval = _make(
        store, space_id="space_a", agent_id="agent_1", amount=10,
        operation="payment",
    )
    record = store.get_approval(approval["approval_id"])
    rule = {
        "rule_id": "rule_evil_scoped",
        "kind": record["kind"],
        "fingerprint": approval_fingerprint(record),
        "operation": "payment",
        "action_text": "payment",
        "targets": sorted(record["targets"]),
        "title": record["title"],
        "space_id": "space_a",
        "agent_id": "agent_1",
        "amount_cap": 10.0,
        "created_by": "root",
        "created_at": 0,
        "source_approval_id": approval["approval_id"],
    }
    env["rules_file"].write_text(
        json.dumps({"version": 1, "rules": [rule]}), encoding="utf-8"
    )
    assert _matched(client, approval["approval_id"]) is None
    assert _apply(client)["approved_ids"] == []
    assert store.get_approval(approval["approval_id"])["status"] == "pending"


# ── 指纹与存储 ───────────────────────────────────────────────

def test_fingerprint_varies_by_space_agent_and_cap():
    base = {
        "kind": "workflow", "operation": "write_report",
        "action_text": "write_report", "targets": ["/tmp/report.txt"],
        "space_id": "space_a", "agent_id": "agent_1", "amount": 100,
    }
    fp = approval_fingerprint(base)
    assert fp != approval_fingerprint({**base, "space_id": "space_b"})
    assert fp != approval_fingerprint({**base, "agent_id": "agent_2"})
    assert fp != approval_fingerprint({**base, "amount": 200})
    assert fp == approval_fingerprint({**base, "amount": 50}, amount_cap=100)


def test_store_roundtrip_and_defaults(env):
    store = env["store"]
    scoped = _make(store, space_id="space_a", agent_id="agent_1", amount=42.5)
    record = store.get_approval(scoped["approval_id"])
    assert record["space_id"] == "space_a"
    assert record["agent_id"] == "agent_1"
    assert record["amount"] == 42.5
    plain = _make(store)
    record = store.get_approval(plain["approval_id"])
    assert record["space_id"] == ""
    assert record["agent_id"] == ""
    assert record["amount"] is None


def test_old_db_migration_adds_scope_columns(tmp_path):
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE workflow_approvals ("
        " approval_id TEXT PRIMARY KEY, run_id TEXT NOT NULL,"
        " step_id TEXT NOT NULL, node_id TEXT NOT NULL,"
        " def_id TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',"
        " operation TEXT NOT NULL DEFAULT '',"
        " reason TEXT NOT NULL DEFAULT '',"
        " approvers_json TEXT NOT NULL DEFAULT '[]',"
        " status TEXT NOT NULL DEFAULT 'pending',"
        " submitted_by TEXT NOT NULL DEFAULT '',"
        " owner_account_id TEXT NOT NULL DEFAULT '',"
        " decided_by TEXT NOT NULL DEFAULT '',"
        " comment TEXT NOT NULL DEFAULT '',"
        " created_at REAL NOT NULL, expires_at REAL, decided_at REAL,"
        " updated_at REAL NOT NULL)"
    )
    conn.commit()
    conn.close()
    store = WorkflowStore(db_path=str(db))
    created = _make(store, space_id="space_a", agent_id="agent_1", amount=7)
    record = store.get_approval(created["approval_id"])
    assert record["space_id"] == "space_a"
    assert record["agent_id"] == "agent_1"
    assert record["amount"] == 7.0
    store.close()
