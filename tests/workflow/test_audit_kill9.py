"""Kill -9 mid-decision: zero lost decisions (Phase 1 item 2).

The driver subprocess is killed with SIGKILL while it sleeps inside
``store.decide_approval`` — i.e. AFTER the write-ahead audit row landed
and BEFORE the state commit. After the "restart" (fresh processes
reopening the same files) the decision must be in exactly one of the two
safe states, never decided-without-audit:

  * approval still pending + one orphan decided event on the chain
    (reconciliation reports it as a warning), and the retry reuses that
    row (no duplicate decided event) and executes exactly once.
"""
from __future__ import annotations

import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from src.kernels.audit import AuditStore
from src.workflow.audit_reconciliation import reconcile_approval_audit
from src.workflow.engine import ExecutionBridge, NodeFailure, WorkflowRuntime
from src.workflow.store import StoreError, WorkflowStore


class _FakeBridge(ExecutionBridge):
    def submit_task(self, *, instruction, scope, project_id, owner_account_id, employee_name):
        return {"goal_id": "goal-task", "state": "running"}

    def run_agent(self, *, instruction, scope, project_id, owner_account_id,
                  employee_name, timeout_seconds, should_stop=None):
        raise NodeFailure("should not run", code="fake_failure")

    def notify(self, *, message, level, run_id, definition_name, node_name):
        return {"delivered": ["event"], "message": message}


def _count_decided_events(audit_db: str, approval_id: str) -> int:
    conn = sqlite3.connect(audit_db)
    try:
        rows = conn.execute(
            "SELECT details FROM audit_events"
        ).fetchall()
    finally:
        conn.close()
    count = 0
    for (details,) in rows:
        try:
            data = json.loads(details) if details else {}
        except ValueError:
            continue
        if (
            data.get("action") == "workflow.approval.decided"
            and data.get("approval_id") == approval_id
        ):
            count += 1
    return count


def _wait_for(path: Path, timeout: float = 60.0) -> None:
    deadline = time.time() + timeout
    while not path.exists():
        if time.time() > deadline:
            raise AssertionError(f"timed out waiting for {path}")
        time.sleep(0.1)


@pytest.mark.slow
def test_kill9_mid_decision_loses_nothing(tmp_path):
    repo_root = str(Path(__file__).resolve().parents[2])
    wf_db = str(tmp_path / "wf.db")
    audit_db = str(tmp_path / "audit.db")
    sentinel = tmp_path / "sentinel.txt"
    info_path = tmp_path / "info.json"
    driver = Path(__file__).resolve().parent / "_kill9_driver.py"
    env = dict(os.environ)
    env["PYTHONPATH"] = repo_root
    env["HOME"] = str(tmp_path)

    proc = subprocess.Popen(
        [sys.executable, str(driver), "decide", wf_db, audit_db,
         str(sentinel), str(info_path)],
        cwd=repo_root, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        _wait_for(sentinel)
        with open(info_path, encoding="utf-8") as fh:
            info = json.load(fh)
        approval_id = info["approval_id"]
        # The write-ahead audit row MUST already be on disk before the kill.
        assert _count_decided_events(audit_db, approval_id) == 1

        proc.kill()  # SIGKILL mid-decision
        proc.wait(timeout=10)
        assert proc.returncode == -signal.SIGKILL
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)

    # --- "restart": fresh processes reopen the same files. ---
    wf_store = WorkflowStore(wf_db)
    audit_store = AuditStore(db_path=audit_db)

    # Safe state: approval still pending (state commit never ran), the
    # decided event present exactly once (orphan, not lost).
    assert wf_store.get_approval(approval_id)["status"] == "pending"
    assert _count_decided_events(audit_db, approval_id) == 1

    # Reconciliation reports the orphan (warning) and nothing critical.
    report = reconcile_approval_audit(wf_store, audit_store)
    assert report["counts"]["critical"] == 0
    kinds = [g["kind"] for g in report["gaps"]]
    assert kinds == ["orphan_decided_event"]
    orphan_event_id = report["gaps"][0]["events"][0]["event_id"]
    assert orphan_event_id

    # Retry in a FRESH process reopening the same files (a real restart:
    # its audit store is audit_db, so the dedupe can see the orphan row).
    retry = subprocess.run(
        [sys.executable, str(driver), "retry", wf_db, audit_db, approval_id],
        cwd=repo_root, env=env,
        capture_output=True, text=True, timeout=120,
    )
    assert retry.returncode == 0, retry.stdout + retry.stderr
    result_audit = json.loads(retry.stdout.strip().splitlines()[-1])
    assert result_audit["ok"] is True
    assert result_audit["reused"] is True
    assert result_audit["receipt"]["event_id"] == orphan_event_id
    assert _count_decided_events(audit_db, approval_id) == 1

    # The decision executed exactly once; receipt verifies on the chain.
    wf_store2 = WorkflowStore(wf_db)
    assert wf_store2.get_approval(approval_id)["status"] == "approved"
    receipt = result_audit["receipt"]
    assert receipt["event_id"]
    stored = audit_store.get_event(receipt["event_id"])
    assert stored is not None
    assert stored["event_hash"] == receipt["event_hash"]
    ok, _count = audit_store.verify_integrity()
    assert ok is True

    # A second approve is still 409 (exactly-once at the state layer).
    # Safe in-process: the 409 pre-check raises before any audit write,
    # so the parent process's own (different) audit store is untouched.
    runtime = WorkflowRuntime(wf_store2, _FakeBridge())
    with pytest.raises(StoreError) as excinfo:
        runtime.apply_approval_decision(
            approval_id, decision="approved", decided_by="root"
        )
    assert excinfo.value.status_code == 409
    assert _count_decided_events(audit_db, approval_id) == 1
