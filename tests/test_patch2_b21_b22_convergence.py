"""B21 remainder / B22 avatar patch-overlap convergence (2026-12-21 shard A).

B21: host-command approvals (same DB file as the workflow store) move
into the single workflow_approvals ledger (kind='host_command'); the
legacy host_command_approvals table is migrated and dropped, one-shot
consume / fingerprint / self-approval semantics unchanged, and neither
the workflow engine nor the store may decide host rows directly
(that would bypass fingerprint + one-shot consume).

The remaining B21 stores are NOT approval-instance ledgers and are
pinned here as load-bearing C candidates, not silently merged:
- permission_center approval_requests + approval_claims: chat-card
  one-shot consume / claim lease state machine, claim+consume in one
  BEGIN IMMEDIATE transaction in permission_center.db;
- permission_center agent_approvals: per-agent approval *policy
  binding* config (PK agent_id), not approval instances;
- kernels _sovereignty grants: in-memory short-TTL capability
  credentials; restart loss is fail-closed by design;
- approvals_center_rules.json: standing allow-always rules, not
  approval instances.

B22: avatar adapter keeps ONE kernel EventBus subscription; push.*
events arriving on that subscription are mapped by apply_push_event.
No second PushHub queue subscription / consumer thread.
"""
from __future__ import annotations

import json
import sqlite3
import time

import pytest

from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.models import HostCommandRequest
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import StoreError, WorkflowStore


def _tables(path):
    with sqlite3.connect(str(path)) as conn:
        return {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}


def _req(**kw):
    base = dict(command="rm report.txt", actor="bot-1", adapter="shell",
                use_shell=False, cwd="/home/alice/workspace",
                capabilities_required=["fs.delete"])
    base.update(kw)
    return HostCommandRequest(**base)


def test_b21_host_approval_lands_in_workflow_ledger_only(tmp_path):
    path = tmp_path / "ledger.db"
    ai = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    ar = ai.request(_req(), reason="cleanup")
    assert "host_command_approvals" not in _tables(path)
    row = WorkflowStore(str(path)).get_approval(ar.approval_id)
    assert row is not None
    assert row["kind"] == "host_command"
    assert row["status"] == "pending"
    assert row["reason"] == "cleanup"
    assert row["submitted_by"] == "bot-1"
    assert row["owner_account_id"] == ""
    summary = json.loads(row["summary_json"])
    assert summary["command"] == "rm report.txt"
    assert summary["cwd"] == "/home/alice/workspace"
    assert summary["capabilities_required"] == ["fs.delete"]
    # Self-approval still refused; human grant + one-shot consume.
    assert ai.grant(ar.approval_id, by="bot-1") is False
    assert ai.grant(ar.approval_id, by="human") is True
    assert ai.granted_id_for(_req()) == ar.approval_id
    # Fingerprint: same command, different cwd / more capability.
    assert ai.granted_id_for(_req(cwd="/etc")) is None
    assert ai.granted_id_for(
        _req(capabilities_required=["fs.delete", "net.admin"])) is None
    # Restart recovery from the single ledger; consume exactly once.
    ai2 = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    assert ai2.is_granted(ar.approval_id) is True
    assert ai2.consume(ar.approval_id) is True
    assert ai2.consume(ar.approval_id) is False
    ai3 = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    assert ai3.is_granted(ar.approval_id) is False
    row = WorkflowStore(str(path)).get_approval(ar.approval_id)
    assert row["status"] == "consumed"
    assert row["consumed_at"] is not None
    assert "host_command_approvals" not in _tables(path)


def test_b21_legacy_host_table_migrated_and_dropped(tmp_path):
    path = tmp_path / "ledger.db"
    now = time.time()
    summary = {"command": "rm report.txt", "adapter": "shell",
               "use_shell": False, "actor": "bot-1",
               "cwd": "/home/alice/workspace",
               "capabilities_required": ["fs.delete"]}
    with sqlite3.connect(str(path)) as conn:
        conn.execute(
            "CREATE TABLE host_command_approvals ("
            " approval_id TEXT PRIMARY KEY, reason TEXT NOT NULL DEFAULT '',"
            " summary_json TEXT NOT NULL DEFAULT '{}',"
            " status TEXT NOT NULL DEFAULT 'pending',"
            " created_at REAL NOT NULL DEFAULT 0, expires_at REAL,"
            " decided_by TEXT, decided_at REAL, consumed_at REAL)")
        conn.execute(
            "INSERT INTO host_command_approvals VALUES"
            " ('approval-legacy1','cleanup',?,'granted',?,?, 'human',?,NULL)",
            (json.dumps(summary), now, now + 3600, now))
        conn.commit()
    ai = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    assert "host_command_approvals" not in _tables(path)
    assert ai.is_granted("approval-legacy1") is True
    assert ai.granted_id_for(_req()) == "approval-legacy1"
    assert ai.consume("approval-legacy1") is True
    row = WorkflowStore(str(path)).get_approval("approval-legacy1")
    assert row["kind"] == "host_command" and row["status"] == "consumed"


def test_b21_engine_and_store_refuse_direct_host_decision(tmp_path):
    path = tmp_path / "ledger.db"
    ai = ApprovalInterface(persist_path=path, audit_hook=lambda e: None)
    ar = ai.request(_req(), reason="cleanup")
    store = WorkflowStore(str(path))
    runtime = WorkflowRuntime(store=store)
    with pytest.raises(StoreError) as exc:
        runtime.apply_approval_decision(
            ar.approval_id, decision="approved", decided_by="hughes")
    assert exc.value.status_code == 409
    with pytest.raises(StoreError) as exc2:
        store.decide_approval(
            ar.approval_id, decision="approved", decided_by="hughes")
    assert exc2.value.status_code == 409
    # Still pending: fingerprint/one-shot authority was not bypassed.
    assert ai.pending()[ar.approval_id].status == "pending"
    assert ai.grant(ar.approval_id, by="human") is True


def test_b21_pc_agent_approvals_is_policy_binding_not_instances(tmp_path):
    """C candidate pin: agent_approvals is per-agent config (upsert by
    agent_id), approval_requests+claims keep claim/consume atomicity
    in the permission-center DB. Neither is a workflow instance row."""
    from src.permission_center.store import PermissionCenterStore

    store = PermissionCenterStore(str(tmp_path / "pc.db"))
    store.upsert_agent_approval({
        "agent_id": "bot-1", "mode": "custom", "policy_id": None,
        "policy_mode": "ask_risky", "rules": {"x": 1},
        "granted_by": "hughes", "granted_at": "2026-12-21T00:00:00+00:00",
        "updated_at": "2026-12-21T00:00:00+00:00"})
    store.upsert_agent_approval({
        "agent_id": "bot-1", "mode": "inherit_global", "policy_id": None,
        "policy_mode": None, "rules": {},
        "granted_by": "hughes", "granted_at": "2026-12-21T00:00:00+00:00",
        "updated_at": "2026-12-21T01:00:00+00:00"})
    row = store.get_agent_approval("bot-1")
    assert row["mode"] == "inherit_global"  # one config row, overwritten


def test_b21_sovereignty_grants_are_memory_ttl_credentials():
    """C candidate pin: sovereignty grants live in process memory with
    a hard TTL ceiling; persisting them into workflow_approvals would
    let a capability credential survive restart (fail-open change)."""
    from src.kernels import _sovereignty as sov

    assert sov.MAX_GRANT_TTL_SECONDS <= 3600.0
    assert isinstance(sov._grants, dict)


def test_b22_avatar_single_kernel_subscription_maps_push():
    """push.* on the kernel subscription maps via apply_push_event;
    no attach_push_hub queue subscription remains."""
    import src.avatar_state_adapters as adapters
    from src.avatar_state import AvatarState
    from src.avatar_state_adapters import reset_avatar_engine
    from src.kernels.event import Event

    assert not hasattr(adapters, "attach_push_hub")
    engine = reset_avatar_engine()
    event = Event(
        type="push.bot.status", source="gateway.push",
        data={"bot_id": "bot-push", "status": "thinking"},
        metadata={"push_type": "bot.status", "push_at": "t",
                  "audience": {}})
    assert adapters.apply_kernel_event(engine, event) is True
    assert engine.snapshot("bot-push").state is AvatarState.THINKING
    # Dict shape (no metadata) also routes by stripping push. prefix.
    assert adapters.apply_kernel_event(engine, {
        "type": "push.task.lifecycle",
        "data": {"bot_id": "bot-push", "task_id": "t1",
                 "event": "taken_over"},
    }) is True
    assert engine.snapshot("bot-push").state is AvatarState.WORKING
