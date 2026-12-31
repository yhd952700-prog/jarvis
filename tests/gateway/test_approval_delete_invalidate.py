"""Core-fusion batch3 shard C: approval card delete/invalidate API.

Negative tests first (2026-12-19): a decided card can never be deleted
or invalidated, other owners / other Spaces get 404, an approver who is
not the owner gets 403, run/plan-bound cards refuse (no orphan run or
plan), audit failure blocks the mutation, and the skill-draft rollback
path deletes the card before the skill record so no card points at a
deleted skill.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import build_router
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import StoreError

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)
OTHER = GoalViewer(principal="mallory", subtree=("mallory",), is_root=False)
# Sees root's cards (subtree) and is an approver, but is not the owner.
APPROVER = GoalViewer(principal="boss", subtree=("boss", "root"), is_root=False)


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    holder = {"viewer": ROOT}
    app = FastAPI()
    app.include_router(build_router(lambda: holder["viewer"]))
    client = TestClient(app)
    yield {"store": store_module.get_workflow_store(), "client": client,
           "holder": holder, "runtime": runtime}
    engine_module.reset_workflow_runtime()
    store_module.reset_workflow_stores()


def _make(store, *, kind="skill_draft", run_id="", ref_id="skill-1",
          owner="root", approvers=("root", "boss"), space_id="space-a",
          timeout=1800):
    return store.create_approval(
        run_id=run_id, step_id="", node_id="", def_id="adhoc",
        title="Skill 草稿待审", operation="skill_draft.approve", reason="",
        approvers=list(approvers), submitted_by=owner,
        owner_account_id=owner, timeout_seconds=timeout, kind=kind,
        action_text="批准 Skill 草稿 skill-1", targets=["skill-1"],
        ref_id=ref_id, space_id=space_id,
    )


# ── store layer ──────────────────────────────────────────────

def test_store_delete_pending_then_decision_funnel_404(env):
    store, runtime = env["store"], env["runtime"]
    card = _make(store)
    deleted = store.delete_approval(
        card["approval_id"], actor="root", owners=["root"],
        space_id="space-a", reason="rollback")
    assert deleted["approval_id"] == card["approval_id"]
    assert store.get_approval(card["approval_id"]) is None
    with pytest.raises(StoreError) as exc:
        runtime.apply_approval_decision(
            card["approval_id"], decision="approved", decided_by="root")
    assert exc.value.status_code == 404


def test_store_invalidate_pending_then_decision_funnel_409(env):
    store, runtime = env["store"], env["runtime"]
    card = _make(store)
    updated = store.invalidate_approval(
        card["approval_id"], actor="root", owners=["root"],
        space_id="space-a", reason="superseded by retry")
    assert updated["status"] == "invalidated"
    assert updated["decided_by"] == "root"
    with pytest.raises(StoreError) as exc:
        runtime.apply_approval_decision(
            card["approval_id"], decision="approved", decided_by="root")
    assert exc.value.status_code == 409
    assert store.get_approval(card["approval_id"])["status"] == "invalidated"


@pytest.mark.parametrize("status", ["approved", "rejected", "expired",
                                    "superseded", "executed", "invalidated"])
def test_store_decided_card_cannot_be_deleted_or_invalidated(env, status):
    store = env["store"]
    card = _make(store)
    if status in ("approved", "rejected"):
        store.decide_approval(card["approval_id"], decision=status,
                              decided_by="root")
    elif status == "invalidated":
        store.invalidate_approval(card["approval_id"], actor="root",
                                  owners=["root"])
    else:
        # Terminal states without a public transition in this fixture:
        # write the status the same way expire/supersede/consume do.
        with store._tx() as conn:
            conn.execute(
                "UPDATE workflow_approvals SET status = ? WHERE approval_id = ?",
                (status, card["approval_id"]))
    for mutate in (store.delete_approval, store.invalidate_approval):
        with pytest.raises(StoreError) as exc:
            mutate(card["approval_id"], actor="root", owners=["root"])
        assert exc.value.status_code == 409
    assert store.get_approval(card["approval_id"])["status"] == status


def test_store_other_owner_and_cross_space_are_404(env):
    store = env["store"]
    card = _make(store)
    for kwargs in ({"owners": ["mallory"]},
                   {"owners": ["root"], "space_id": "space-b"}):
        for mutate in (store.delete_approval, store.invalidate_approval):
            with pytest.raises(StoreError) as exc:
                mutate(card["approval_id"], actor="mallory", **kwargs)
            assert exc.value.status_code == 404
    assert store.get_approval(card["approval_id"])["status"] == "pending"


def test_store_run_or_plan_bound_card_refuses_409(env):
    store = env["store"]
    run_card = _make(store, kind="workflow", run_id="run_1", ref_id="")
    plan_card = _make(store, kind="plan", ref_id="plan-1")
    for card in (run_card, plan_card):
        for mutate in (store.delete_approval, store.invalidate_approval):
            with pytest.raises(StoreError) as exc:
                mutate(card["approval_id"], actor="root", owners=["root"])
            assert exc.value.status_code == 409
        assert store.get_approval(card["approval_id"])["status"] == "pending"


def test_store_actor_required_and_missing_card_404(env):
    store = env["store"]
    card = _make(store)
    with pytest.raises(StoreError) as exc:
        store.delete_approval(card["approval_id"], actor="", owners=["root"])
    assert exc.value.status_code == 403
    with pytest.raises(StoreError) as exc:
        store.delete_approval("ap_missing", actor="root", owners=["root"])
    assert exc.value.status_code == 404
    assert store.get_approval(card["approval_id"])["status"] == "pending"


# ── HTTP layer ───────────────────────────────────────────────

def test_http_delete_and_invalidate_happy_path_with_audit_receipt(env):
    store, client = env["store"], env["client"]
    card = _make(store)
    res = client.request(
        "DELETE", f"/v1/approvals/{card['approval_id']}",
        params={"space_id": "space-a"}, json={"reason": "撤回待办"})
    assert res.status_code == 200, res.text
    assert res.json()["deleted"] is True
    assert res.json()["audit_receipt"]
    assert store.get_approval(card["approval_id"]) is None

    card2 = _make(store)
    res = client.post(f"/v1/approvals/{card2['approval_id']}/invalidate",
                      json={"reason": "重试已建新卡", "space_id": "space-a"})
    assert res.status_code == 200, res.text
    assert res.json()["approval"]["status"] == "invalidated"
    assert res.json()["audit_receipt"]


def test_http_other_owner_404_approver_not_owner_403(env):
    store, client, holder = env["store"], env["client"], env["holder"]
    # 无 Space 的 legacy 卡：approver 经 subtree 可见但非 owner -> 403；
    # 带 Space 的卡非成员 approver 在 Space 门即中性 404（见跨 Space 测）。
    card = _make(store, space_id="")
    holder["viewer"] = OTHER
    res = client.request("DELETE", f"/v1/approvals/{card['approval_id']}")
    assert res.status_code == 404, res.text
    res = client.post(f"/v1/approvals/{card['approval_id']}/invalidate",
                      json={})
    assert res.status_code == 404, res.text
    holder["viewer"] = APPROVER
    res = client.request("DELETE", f"/v1/approvals/{card['approval_id']}")
    assert res.status_code == 403, res.text
    res = client.post(f"/v1/approvals/{card['approval_id']}/invalidate",
                      json={})
    assert res.status_code == 403, res.text
    assert store.get_approval(card["approval_id"])["status"] == "pending"


def test_http_cross_space_404_and_decided_409(env):
    store, client = env["store"], env["client"]
    card = _make(store)
    res = client.request("DELETE", f"/v1/approvals/{card['approval_id']}",
                         params={"space_id": "space-b"})
    assert res.status_code == 404, res.text
    store.decide_approval(card["approval_id"], decision="approved",
                          decided_by="root")
    res = client.request("DELETE", f"/v1/approvals/{card['approval_id']}")
    assert res.status_code == 409, res.text
    res = client.post(f"/v1/approvals/{card['approval_id']}/invalidate",
                      json={})
    assert res.status_code == 409, res.text
    assert store.get_approval(card["approval_id"])["status"] == "approved"


def test_http_audit_failure_blocks_mutation(env, monkeypatch):
    store, client = env["store"], env["client"]
    card = _make(store)
    monkeypatch.setattr(
        engine_module, "_audit",
        lambda *a, **k: {"ok": False, "error": "audit down", "receipt": None})
    res = client.request("DELETE", f"/v1/approvals/{card['approval_id']}")
    assert res.status_code == 503, res.text
    res = client.post(f"/v1/approvals/{card['approval_id']}/invalidate",
                      json={})
    assert res.status_code == 503, res.text
    assert store.get_approval(card["approval_id"])["status"] == "pending"


def test_summary_counts_invalidated(env):
    store, client = env["store"], env["client"]
    card = _make(store)
    store.invalidate_approval(card["approval_id"], actor="root",
                              owners=["root"])
    res = client.get("/v1/approvals/summary")
    assert res.status_code == 200, res.text
    assert res.json()["by_status"]["invalidated"] == 1
    assert res.json()["pending"] == 0


# ── skill rollback wiring ────────────────────────────────────

def test_skill_card_carries_space_and_rollback_deletes_card(env, tmp_path,
                                                            monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data2"))
    from src.gateway.skill_draft_chain import (
        delete_skill_approval_card, submit_chain_draft)
    from src.gateway.skill_store import SkillStore

    skill_store = SkillStore()
    record = submit_chain_draft(
        skill_store,
        {"name": "发票核对", "description": "核对发票",
         "content": "---\nname: invoice-check\ndescription: 核对发票\n---\n\n# 核对\n\n逐项核对。\n",
         "grade": "A"},
        submitted_by="root", owner_account_id="root",
        approval_store=env["store"], space_id="space-a")
    approval_id = (record.get("metadata") or {}).get("approval_id")
    assert approval_id
    card = env["store"].get_approval(approval_id)
    assert card["space_id"] == "space-a"
    # Cross-Space rollback assertion refuses; card + skill stay.
    with pytest.raises(Exception):
        delete_skill_approval_card(
            approval_id, actor="root", owners=["root"], space_id="space-b",
            approval_store=env["store"])
    assert env["store"].get_approval(approval_id)["status"] == "pending"
    receipt = delete_skill_approval_card(
        approval_id, actor="root", owners=["root"], space_id="space-a",
        approval_store=env["store"])
    assert receipt
    assert env["store"].get_approval(approval_id) is None
