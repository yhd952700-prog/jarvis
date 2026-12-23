"""Audit write failures must be explicit (charter decision 2, item 2).

The #27-3 lesson: a ``workflow.approval.decided`` audit event was lost to
``sqlite3.OperationalError: disk I/O error`` and the hash chain could never
be backfilled -- the gap was permanent and, worse, left no trace at the
time. Two surfacing channels exist:

1. Durable alert file: ``record_audit_failure(db_path, ...)`` appends one
   fsync'd JSON line to ``<db_path>.failures.log`` (1MB cap + tail-truncate),
   so the failure survives the process that suffered it.
2. Fail-closed decisions (Phase 1 item 2, supersedes the old "surface but
   proceed" policy): ``WorkflowRuntime.apply_approval_decision`` writes
   the audit row BEFORE the state commit; if the write ultimately fails it
   raises StoreError 503 ``audit_unavailable`` and the decision does NOT
   happen. The approval stays pending and the caller retries.
"""
from __future__ import annotations

import os
import sqlite3

import pytest

from src.kernels import audit as audit_mod
from src.kernels.audit import (
    AuditEventType,
    AuditScope,
    AuditStore,
    audit_failure_alerts_path,
    get_audit_failure_count,
    read_audit_failure_alerts,
    record_audit_failure,
)
from src.workflow.definition import builtin_submit_approve_execute_archive
from src.workflow.engine import ExecutionBridge, NodeFailure, WorkflowRuntime
from src.workflow.store import StoreError, WorkflowStore


# --- store-level: durable alert file ---------------------------------------


def test_failed_write_leaves_durable_alert(tmp_path):
    db_path = str(tmp_path / "audit.db")
    store = AuditStore(db_path=db_path)
    store.log_event(
        AuditEventType.STATE_CHANGE, "root", AuditScope.L1, "success",
        {"action": "seed"}, correlation_id="seed-1",
    )
    assert read_audit_failure_alerts(db_path) == []
    before = get_audit_failure_count()

    # Deterministic unhealable failure: a merely closed connection now
    # self-heals (reopen once, retry) by design, so close it AND make the
    # reopen impossible by replacing the db file with a directory.
    # _log_event_locked must record the failure durably, then re-raise.
    store._conn.close()
    os.rename(db_path, db_path + ".bak")
    for suffix in ("-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.rename(db_path + suffix, db_path + suffix + ".bak")
    os.mkdir(db_path)
    try:
        with pytest.raises(Exception, match="unable to open"):
            store.log_event(
                AuditEventType.STATE_CHANGE, "root", AuditScope.L1, "success",
                {"action": "workflow.approval.decided"}, correlation_id="lost-1",
            )
    finally:
        os.rmdir(db_path)
        os.rename(db_path + ".bak", db_path)
        for suffix in ("-wal", "-shm"):
            if os.path.exists(db_path + suffix + ".bak"):
                os.rename(db_path + suffix + ".bak", db_path + suffix)

    assert get_audit_failure_count() == before + 1
    alerts_path = audit_failure_alerts_path(db_path)
    assert os.path.exists(alerts_path)
    alerts = read_audit_failure_alerts(db_path)
    assert len(alerts) == 1
    assert alerts[0]["kind"] == "log_event"
    assert "unable to open" in (alerts[0]["error"] or "").lower()
    assert alerts[0]["db_path"] == db_path
    # The failed store sits in reopen-backoff; a fresh store on the
    # restored file reports the same alert surface.
    stats = AuditStore(db_path=db_path).get_stats()
    assert stats["failure_alerts_file"] == alerts_path
    assert stats["failures"] == before + 1


def test_alert_file_caps_at_1mb(tmp_path):
    db_path = str(tmp_path / "audit.db")
    alerts_path = audit_failure_alerts_path(db_path)
    junk = "".join(f'{{"junk": "{i:06d}"}}\n' for i in range(60000))
    assert len(junk.encode("utf-8")) > 1_048_576
    with open(alerts_path, "w", encoding="utf-8") as fh:
        fh.write(junk)

    record_audit_failure(db_path, kind="log_event", error=RuntimeError("disk I/O error"))

    assert os.path.getsize(alerts_path) <= 1_048_576
    alerts = read_audit_failure_alerts(db_path)
    assert alerts[-1]["kind"] == "log_event"
    assert "disk I/O error" in (alerts[-1]["error"] or "")


def test_record_audit_failure_without_db_path_is_memory_only():
    before = get_audit_failure_count()
    record_audit_failure()  # policy-kernel call sites: no database context.
    assert get_audit_failure_count() == before + 1


def test_alert_file_missing_reads_as_empty(tmp_path):
    assert read_audit_failure_alerts(str(tmp_path / "never-created.db")) == []


# --- workflow-level: response surfacing ------------------------------------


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


def test_rejected_decision_surfaces_audit_failure(wf_store, monkeypatch):
    """Audit store down -> decision is REJECTED fail-closed (Phase 1 item 2).

    Mirrors tests/test_workflow_engine.py::test_rejection_terminates_run,
    with log_event forced to raise (the #27-3 disk I/O error shape).

    Supersedes the old "surface but proceed" expectation: the decision is
    no longer persisted first and merely reported — the audit row is
    written BEFORE the state commit, so a failed write means no decision
    happened at all. The approval stays pending and the caller retries.
    """
    runtime = WorkflowRuntime(wf_store, _FakeBridge())
    record = wf_store.create_definition(
        builtin_submit_approve_execute_archive(),
        owner_account_id="root",
        created_by="root",
    )
    run = runtime.start_run(
        record,
        inputs={"instruction": "不该被执行"},
        submitted_by="root",
        owner_account_id="root",
        background=False,
    )
    approval = wf_store.list_approvals(status="pending")[0]

    def _boom(*args, **kwargs):
        raise RuntimeError("disk I/O error")

    monkeypatch.setattr(audit_mod, "log_event", _boom)
    with pytest.raises(StoreError) as excinfo:
        runtime.apply_approval_decision(
            approval["approval_id"], decision="rejected", decided_by="root", comment="范围太大"
        )
    assert excinfo.value.status_code == 503
    assert excinfo.value.code == "audit_unavailable"
    assert "disk I/O error" in excinfo.value.message

    # Nothing decided: approval still pending, run still waiting, no
    # rejection recorded anywhere.
    assert wf_store.get_approval(approval["approval_id"])["status"] == "pending"
    final = wf_store.get_run(run["run_id"])
    assert final["status"] == "waiting_approval"
    assert not final.get("error")

    # The same rejection, retried with a healthy audit path, lands exactly
    # once (recovery path, not a second decision).
    monkeypatch.undo()
    result = runtime.apply_approval_decision(
        approval["approval_id"], decision="rejected", decided_by="root", comment="范围太大"
    )
    assert result["audit"]["ok"] is True
    assert result["audit"]["receipt"]["event_id"]
    final = wf_store.get_run(run["run_id"])
    assert final["status"] == "cancelled"
    assert final["outcome"] == "rejected"
    assert "范围太大" in final["error"]


def test_approved_decision_reports_audit_ok(wf_store):
    """Happy path: audit lands, response says ok (no behaviour change)."""
    runtime = WorkflowRuntime(wf_store, _FakeBridge())
    record = wf_store.create_definition(
        builtin_submit_approve_execute_archive(),
        owner_account_id="root",
        created_by="root",
    )
    runtime.start_run(
        record,
        inputs={"instruction": "做周报"},
        submitted_by="root",
        owner_account_id="root",
        background=False,
    )
    approval = wf_store.list_approvals(status="pending")[0]
    result = runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    assert result["audit"]["ok"] is True
    assert result["audit"]["error"] is None
    # Fail-closed receipt (Phase 1 item 2): id + hash of the landed row.
    receipt = result["audit"]["receipt"]
    assert receipt["event_id"]
    assert receipt["event_hash"]
    assert receipt["link_hash"]
