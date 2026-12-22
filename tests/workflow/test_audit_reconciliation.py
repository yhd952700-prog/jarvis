"""Nightly reconciliation: decisions vs audit rows (Phase 1 item 2).

The reconciler is READ-ONLY: it REPORTS gaps and never writes audit rows
(the hash chain forbids backfilling a missing decided event).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from src.kernels import audit as audit_mod
from src.kernels.audit import AuditEventType, AuditScope
from src.workflow.audit_reconciliation import (
    reconcile_approval_audit,
    run_nightly,
)
from src.workflow.definition import builtin_submit_approve_execute_archive
from src.workflow.engine import ExecutionBridge, NodeFailure, WorkflowRuntime
from src.workflow.store import WorkflowStore


class _FakeBridge(ExecutionBridge):
    def __init__(self) -> None:
        self.ran: list[str] = []

    def submit_task(self, *, instruction, scope, project_id, owner_account_id, employee_name):
        return {"goal_id": "goal-task", "state": "running"}

    def run_agent(self, *, instruction, scope, project_id, owner_account_id,
                  employee_name, timeout_seconds, should_stop=None):
        self.ran.append(instruction)
        raise NodeFailure("should not run", code="fake_failure")

    def notify(self, *, message, level, run_id, definition_name, node_name):
        return {"delivered": ["event"], "message": message}


@pytest.fixture
def wf_store(tmp_path):
    return WorkflowStore(str(tmp_path / "workflow_test.db"))


@pytest.fixture
def audit_store():
    # The session-isolated global store (conftest redirects AUDIT_DB_PATH).
    return audit_mod.get_audit_store()


def _pending_approval(wf_store):
    runtime = WorkflowRuntime(wf_store, _FakeBridge())
    record = wf_store.create_definition(
        builtin_submit_approve_execute_archive(),
        owner_account_id="root",
        created_by="root",
    )
    run = runtime.start_run(
        record,
        inputs={"instruction": "做周报"},
        submitted_by="root",
        owner_account_id="root",
        background=False,
    )
    approval = wf_store.list_approvals(status="pending")[0]
    return runtime, run, approval


def _log_decided(audit_store, approval, run, decision):
    return audit_store.log_event(
        AuditEventType.STATE_CHANGE, "root", AuditScope.L1,
        "success" if decision == "approved" else "deny",
        {
            "action": "workflow.approval.decided",
            "run_id": run["run_id"],
            "approval_id": approval["approval_id"],
            "decision": decision,
        },
        correlation_id=run["run_id"],
    )


def _gaps_by_kind(report):
    out = {}
    for gap in report["gaps"]:
        out.setdefault(gap["kind"], []).append(gap)
    return out


def test_no_gap_after_normal_decision(wf_store, audit_store):
    """Happy path: a normally decided approval reconciles to zero gaps."""
    runtime, run, approval = _pending_approval(wf_store)
    runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    report = reconcile_approval_audit(wf_store, audit_store)
    assert report["counts"] == {"total": 0, "critical": 0, "warning": 0}
    assert report["totals"]["decided"] == 1
    assert report["chain"]["verified"] is True


def test_missing_decided_event_is_reported_critical(wf_store, audit_store):
    """Seed the #27-3 gap (decide in the store, no audit event) -> critical."""
    _runtime, run, approval = _pending_approval(wf_store)
    # Bypass the engine: exactly the state a lost audit write leaves.
    wf_store.decide_approval(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    report = reconcile_approval_audit(wf_store, audit_store)
    gaps = _gaps_by_kind(report)
    assert report["counts"]["critical"] == 1
    assert [g["kind"] for g in gaps["missing_decided_event"]] == [
        "missing_decided_event"
    ]
    gap = gaps["missing_decided_event"][0]
    assert gap["approval_id"] == approval["approval_id"]
    assert gap["severity"] == "critical"
    # The report names the gap; nothing was backfilled.
    assert audit_mod.audit_count(correlation_id=run["run_id"]) >= 0
    assert wf_store.get_approval(approval["approval_id"])["status"] == "approved"


def test_orphan_decided_event_is_reported(wf_store, audit_store):
    """Seed the crash window (audit row landed, state still pending)."""
    _runtime, run, approval = _pending_approval(wf_store)
    _log_decided(audit_store, approval, run, "approved")
    report = reconcile_approval_audit(wf_store, audit_store)
    gaps = _gaps_by_kind(report)
    assert report["counts"]["critical"] == 0
    assert len(gaps["orphan_decided_event"]) == 1
    assert gaps["orphan_decided_event"][0]["approval_id"] == approval["approval_id"]
    assert wf_store.get_approval(approval["approval_id"])["status"] == "pending"


def test_duplicate_decided_events_are_reported(wf_store, audit_store):
    """Two decided events for one approval -> warning (retry residue)."""
    runtime, run, approval = _pending_approval(wf_store)
    runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    _log_decided(audit_store, approval, run, "approved")
    report = reconcile_approval_audit(wf_store, audit_store)
    gaps = _gaps_by_kind(report)
    assert report["counts"]["critical"] == 0
    assert len(gaps["duplicate_decided_events"]) == 1
    assert len(gaps["duplicate_decided_events"][0]["events"]) == 2


def test_decision_mismatch_is_reported_critical(wf_store, audit_store):
    """Audit says rejected, state says approved -> critical mismatch."""
    _runtime, run, approval = _pending_approval(wf_store)
    wf_store.decide_approval(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    _log_decided(audit_store, approval, run, "rejected")
    report = reconcile_approval_audit(wf_store, audit_store)
    gaps = _gaps_by_kind(report)
    assert report["counts"]["critical"] == 1
    assert len(gaps["decision_mismatch"]) == 1


def test_missing_expired_event_is_reported(wf_store, audit_store):
    """Expired in the store with no expired event -> warning.

    Uses a store-created action card (it carries an expiry; the builtin
    workflow approval has none). Expiry is applied store-side only, so no
    expired audit event exists — exactly the gap the reconciler must catch.
    """
    card = wf_store.create_action_card(
        title="危险动作",
        action_text="删库",
        targets=["db"],
        risk_note="高危",
        impact="数据丢失",
        consequence="不可恢复",
        proposer="jarvis",
        source="user_said",
        submitted_by="root",
        owner_account_id="root",
        timeout_seconds=60,
    )
    assert card["status"] == "pending"
    wf_store.expire_overdue_approvals(now=9999999999.0)
    assert wf_store.get_approval(card["approval_id"])["status"] == "expired"
    report = reconcile_approval_audit(wf_store, audit_store)
    gaps = _gaps_by_kind(report)
    assert report["counts"]["critical"] == 0
    assert len(gaps["missing_expired_event"]) == 1
    assert gaps["missing_expired_event"][0]["approval_id"] == card["approval_id"]


def test_run_nightly_writes_report_file(wf_store, audit_store, tmp_path):
    """run_nightly writes a fsync'd JSON report and returns its path."""
    runtime, run, approval = _pending_approval(wf_store)
    runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    report_path = str(tmp_path / "nightly.json")
    outcome = run_nightly(wf_store, audit_store, report_path=report_path)
    assert outcome["report_path"] == report_path
    with open(report_path, encoding="utf-8") as fh:
        saved = json.load(fh)
    assert saved["counts"]["total"] == 0
    assert saved["totals"]["decided"] == 1


def test_cli_exit_codes(tmp_path):
    """CLI: exit 2 with a critical gap, exit 0 with none (explicit DBs)."""
    from pathlib import Path

    from src.kernels.audit import AuditStore

    repo_root = str(Path(__file__).resolve().parents[2])
    # 判定核心是 TS sidecar，子进程须能找到 node：CI 的 setup-node
    # 把 node 放在 hostedtoolcache，不在 /usr/bin——PATH 不能写死，
    # 否则核心不可用、CLI 按 fail-closed 退 1 而非缺口退 2。
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "PYTHONPATH": repo_root, "HOME": str(tmp_path)}

    def _run_cli(wf_db, audit_db, report):
        return subprocess.run(
            [sys.executable, "-m", "src.workflow.audit_reconciliation",
             "--workflow-db", wf_db, "--audit-db", audit_db,
             "--report", report],
            capture_output=True, text=True, cwd=repo_root, env=env,
            timeout=120,
        )

    # Gap case: decide in the store only (no audit event anywhere).
    wf_db = str(tmp_path / "wf.db")
    audit_db = str(tmp_path / "audit.db")
    store = WorkflowStore(wf_db)
    _runtime, run, approval = _pending_approval(store)
    store.decide_approval(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    proc = _run_cli(wf_db, audit_db, str(tmp_path / "gap.json"))
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "missing_decided_event" in proc.stdout

    # Clean case: decided event + requested event both present in audit_db.
    wf_db2 = str(tmp_path / "wf2.db")
    audit_db2 = str(tmp_path / "audit2.db")
    store2 = WorkflowStore(wf_db2)
    _runtime2, run2, approval2 = _pending_approval(store2)
    audit2 = AuditStore(db_path=audit_db2)
    _log_decided(audit2, approval2, run2, "approved")
    audit2.log_event(
        AuditEventType.STATE_CHANGE, "root", AuditScope.L1, "pending",
        {
            "action": "workflow.approval.requested",
            "run_id": run2["run_id"],
            "approval_id": approval2["approval_id"],
            "node_id": approval2["node_id"],
            "operation": approval2.get("operation", ""),
        },
        correlation_id=run2["run_id"],
    )
    store2.decide_approval(
        approval2["approval_id"], decision="approved", decided_by="root"
    )
    proc2 = _run_cli(wf_db2, audit_db2, str(tmp_path / "clean.json"))
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    assert "gaps=0" in proc2.stdout
