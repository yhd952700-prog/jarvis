"""Fail-closed approval decisions (Phase 1 item 2 / #27-3).

The #27-3 lesson: a ``workflow.approval.decided`` audit event was lost to
``sqlite3.OperationalError: disk I/O error`` and the decision still returned
HTTP 200 approved — the audit write failure was swallowed in
``WorkflowRuntime._audit`` and the response discarded by the gateway layer.

Fail-closed contract (this file):
* audit write fails (after retry/backoff) -> the decision is REJECTED with a
  clear error (StoreError 503 ``audit_unavailable``); the approval stays
  pending, nothing executes, the run does not advance.
* audit write succeeds -> the response carries a durable receipt
  (``event_id`` + ``event_hash`` + ``link_hash``) the caller can verify
  against the audit chain.
* exactly-once is preserved: a re-approve after a successful decision still
  returns 409; a re-approve after a failed (rejected) decision succeeds.
"""
from __future__ import annotations

import pytest

from src.kernels import audit as audit_mod
from src.kernels.audit import audit_get_event
from src.workflow.definition import builtin_submit_approve_execute_archive
from src.workflow.engine import ExecutionBridge, NodeFailure, WorkflowRuntime
from src.workflow.store import StoreError, WorkflowStore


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


def _decided_events(approval_id, run_id):
    """Decided audit events for one approval, from either correlation id."""
    found = []
    for cid in {approval_id, run_id}:
        for event in audit_mod.audit_query(correlation_id=cid, limit=500):
            details = event.get("details") or {}
            if (
                details.get("action") == "workflow.approval.decided"
                and details.get("approval_id") == approval_id
            ):
                found.append(event)
    return found


def test_audit_failure_rejects_decision_fail_closed(wf_store, monkeypatch):
    """REPRODUCTION (#27-3): audit DB down -> decision must be rejected.

    Before the fix this test fails: the decision lands (approval approved,
    run finished) and only ``result["audit"]["ok"] is False`` hints at the
    lost event. After the fix the call raises and nothing is decided.
    """
    runtime, run, approval = _pending_approval(wf_store)

    def _boom(*args, **kwargs):
        raise RuntimeError("disk I/O error")

    monkeypatch.setattr(audit_mod, "log_event", _boom)
    with pytest.raises(StoreError) as excinfo:
        runtime.apply_approval_decision(
            approval["approval_id"], decision="approved", decided_by="root"
        )
    assert excinfo.value.status_code == 503
    assert excinfo.value.code == "audit_unavailable"
    assert "审计" in excinfo.value.message
    assert "未执行" in excinfo.value.message

    # Nothing executed: approval still pending, run still waiting.
    assert wf_store.get_approval(approval["approval_id"])["status"] == "pending"
    assert wf_store.get_run(run["run_id"])["status"] == "waiting_approval"
    assert _decided_events(approval["approval_id"], run["run_id"]) == []


def test_retry_after_audit_failure_succeeds(wf_store, monkeypatch):
    """A failed (rejected) decision is retryable: no 409, no double execute."""
    runtime, run, approval = _pending_approval(wf_store)

    calls = {"n": 0}

    def _boom_once(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("disk I/O error")
        return audit_mod.get_audit_store().log_event(*args, **kwargs)

    # Patch the engine's imported name via the audit module (engine imports
    # log_event from src.kernels.audit at call time).
    real_log_event = audit_mod.log_event
    monkeypatch.setattr(audit_mod, "log_event", _boom_once)
    with pytest.raises(StoreError) as excinfo:
        runtime.apply_approval_decision(
            approval["approval_id"], decision="approved", decided_by="root"
        )
    assert excinfo.value.code == "audit_unavailable"
    assert wf_store.get_approval(approval["approval_id"])["status"] == "pending"

    # Retry with a healthy audit path: succeeds, executes exactly once.
    monkeypatch.setattr(audit_mod, "log_event", real_log_event)
    result = runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    assert result["audit"]["ok"] is True
    assert wf_store.get_approval(approval["approval_id"])["status"] == "approved"
    assert len(_decided_events(approval["approval_id"], run["run_id"])) == 1
    # And a second approve is still 409 (exactly-once at the state layer).
    with pytest.raises(StoreError) as excinfo2:
        runtime.apply_approval_decision(
            approval["approval_id"], decision="approved", decided_by="root"
        )
    assert excinfo2.value.status_code == 409


def test_approved_decision_returns_verifiable_receipt(wf_store):
    """Happy path: the receipt (id + hash) verifies against the chain."""
    runtime, run, approval = _pending_approval(wf_store)
    result = runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    receipt = result["audit"]["receipt"]
    assert receipt["event_id"]
    assert receipt["event_hash"]
    assert receipt["link_hash"]
    assert receipt["correlation_id"] == run["run_id"]

    stored = audit_get_event(receipt["event_id"])
    assert stored is not None
    assert stored["event_hash"] == receipt["event_hash"]
    assert stored["details"]["action"] == "workflow.approval.decided"
    assert stored["details"]["approval_id"] == approval["approval_id"]
    assert stored["details"]["decision"] == "approved"
    ok, _count = audit_mod.verify_audit_integrity()
    assert ok is True


def test_transient_audit_failure_is_retried(wf_store, monkeypatch):
    """Transient BUSY/LOCKED failures are retried with backoff, then land."""
    import sqlite3
    import time

    runtime, run, approval = _pending_approval(wf_store)
    real_log_event = audit_mod.get_audit_store().log_event
    attempts = {"n": 0}

    def _flaky(*args, **kwargs):
        # Only the decided event is under test. Approving spawns a
        # background resume thread whose own audit writes
        # (policy.evaluate / event.publish / workflow.run.failed) race
        # through this same monkeypatch; counting every log_event made
        # the assertion timing-dependent (observed 5 == 3 once
        # group-commit made the background appends land sooner). Other
        # actions pass straight through, uncounted and unfailed.
        details = args[4] if len(args) > 4 else kwargs.get("details") or {}
        is_decided = (details or {}).get("action") == "workflow.approval.decided"
        if is_decided:
            attempts["n"] += 1
            if attempts["n"] <= 2:
                err = sqlite3.OperationalError("database is locked")
                err.sqlite_errorcode = 5  # SQLITE_BUSY
                raise err
        # The third (real) decided call is the proof the engine retried;
        # give real calls a small bounded retry of their own so ambient
        # contention on the shared session audit store cannot flake the
        # test — the injected failures above are what the engine must
        # ride out, and attempts["n"] == 3 below still asserts exactly
        # that (2 injected failures + 1 success, decided event only).
        last_exc: Exception | None = None
        for _ in range(5):
            try:
                return real_log_event(*args, **kwargs)
            except sqlite3.OperationalError as exc:
                code = getattr(exc, "sqlite_errorcode", None)
                if code is not None and (code & 0xFF) not in (5, 6):
                    raise
                last_exc = exc
                time.sleep(0.05)
        raise last_exc  # type: ignore[misc]

    monkeypatch.setattr(audit_mod, "log_event", _flaky)
    result = runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    assert result["audit"]["ok"] is True
    assert attempts["n"] == 3
    assert wf_store.get_approval(approval["approval_id"])["status"] == "approved"
    assert len(_decided_events(approval["approval_id"], run["run_id"])) == 1
    # The resume thread keeps writing audit events after apply returns;
    # wait for the run to reach a terminal state so those writes cannot
    # leak into the next test's audit store / write-health state
    # (observed inflating audit-lag inflight counts by one).
    deadline = time.time() + 15.0
    while time.time() < deadline:
        if wf_store.get_run(run["run_id"])["status"] in (
            "completed", "failed", "cancelled",
        ):
            break
        time.sleep(0.05)
    assert wf_store.get_run(run["run_id"])["status"] in (
        "completed", "failed", "cancelled",
    )
