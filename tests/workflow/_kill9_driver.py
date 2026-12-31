"""Subprocess driver for the kill -9 test (tests/workflow/test_audit_kill9.py).

NOT collected by pytest (leading underscore). Two modes:
    decide <wf.db> <audit.db> <sentinel> <info.json>
        Build a run waiting on an approval, then call
        apply_approval_decision with store.decide_approval wrapped: the
        wrapper touches <sentinel> and sleeps 30s. The audit-first write
        has already landed when the sentinel appears, so the parent can
        SIGKILL the process mid-decision (audit row landed, state commit
        not started) and verify the restart state.
    retry <wf.db> <audit.db> <approval_id>
        A fresh process reopening the same files ("restart"): retry the
        decision and print the audit dict as JSON. Exits 0 on success.
"""
from __future__ import annotations

import json
import os
import sys
import time


def _make_runtime(store):
    from src.workflow.engine import ExecutionBridge, NodeFailure, WorkflowRuntime

    class FakeBridge(ExecutionBridge):
        def submit_task(self, *, instruction, scope, project_id,
                        owner_account_id, employee_name):
            return {"goal_id": "goal-task", "state": "running"}

        def run_agent(self, *, instruction, scope, project_id,
                      owner_account_id, employee_name, timeout_seconds,
                      should_stop=None):
            raise NodeFailure("should not run", code="fake_failure")

        def notify(self, *, message, level, run_id, definition_name, node_name):
            return {"delivered": ["event"], "message": message}

    return WorkflowRuntime(store, FakeBridge())


def _cmd_decide(wf_db, audit_db, sentinel, info_path):
    os.environ["AUDIT_DB_PATH"] = audit_db
    os.environ["JARVIS_DATA_DIR"] = os.path.dirname(os.path.abspath(wf_db))

    from src.workflow.definition import builtin_submit_approve_execute_archive
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(wf_db)
    runtime = _make_runtime(store)
    record = store.create_definition(
        builtin_submit_approve_execute_archive(),
        owner_account_id="root",
        created_by="root",
    )
    run = runtime.start_run(
        record,
        inputs={"instruction": "kill9 probe"},
        submitted_by="root",
        owner_account_id="root",
        background=False,
    )
    approval = store.list_approvals(status="pending")[0]
    with open(info_path, "w", encoding="utf-8") as fh:
        json.dump(
            {"run_id": run["run_id"], "approval_id": approval["approval_id"]},
            fh,
        )

    real_decide = store.decide_approval

    def decide_and_sleep(*args, **kwargs):
        # The write-ahead audit row has landed by the time this runs.
        with open(sentinel, "w", encoding="utf-8") as fh:
            fh.write("in-decide\n")
        time.sleep(30)  # parent SIGKILLs us here
        return real_decide(*args, **kwargs)

    store.decide_approval = decide_and_sleep  # type: ignore[method-assign]
    result = runtime.apply_approval_decision(
        approval["approval_id"], decision="approved", decided_by="root"
    )
    with open(sentinel, "w", encoding="utf-8") as fh:
        fh.write("done\n")
    print("decided:", json.dumps(result.get("audit") or {}, default=str))
    return 0


def _cmd_retry(wf_db, audit_db, approval_id):
    os.environ["AUDIT_DB_PATH"] = audit_db
    os.environ["JARVIS_DATA_DIR"] = os.path.dirname(os.path.abspath(wf_db))

    from src.workflow.store import WorkflowStore

    store = WorkflowStore(wf_db)
    runtime = _make_runtime(store)
    result = runtime.apply_approval_decision(
        approval_id, decision="approved", decided_by="root"
    )
    print(json.dumps(result.get("audit") or {}, default=str))
    return 0


def main() -> int:
    mode = sys.argv[1]
    if mode == "decide":
        return _cmd_decide(*sys.argv[2:6])
    if mode == "retry":
        return _cmd_retry(*sys.argv[2:5])
    print(f"unknown mode: {mode}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
