"""Route I v6: multi-agent approval-wait timeout + recovery, true runs.

Probed live before fixing (2026-12-31): a task waiting on approval
timed out, the approval stayed pending, a late approve succeeded
but the work was discarded, and re-running the graph executed
nothing -- no recovery path existed. Fixed by
GoalTaskGraph.reset_timed_out_task (generation guard so the late
thread cannot clobber the recovered run) plus attempt-number
advance in the orchestrator so the recovered run does not reuse
the previous idempotency_key.
"""
from __future__ import annotations

import threading
import time

from src.ai.approval import ApprovalWorkflow
from src.ai.orchestration import TeamOrchestrator, build_preassigned_graph

MEMBERS = [{"id": "bot-a", "name": "A", "role": "general"},
           {"id": "bot-b", "name": "B", "role": "general"}]


class _Audit:
    def log_event(self, **kw):
        pass


def _warm():
    # Warm the approval-submit path too: first submit pays import
    # + push-ledger judging (~5.6s locally, ~0.97s in CI run
    # 53176648993) and must not eat the task timeout below.
    ApprovalWorkflow(audit_store=_Audit()).submit("warm", "warm", "bot-a")
    graph = build_preassigned_graph("g-warm-v6", "goal", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}])
    TeamOrchestrator(graph, MEMBERS,
                     lambda b, br, *, idempotency_key: "ok",
                     lead_id="lead", synthesize=False).run("g-warm-v6")


def test_approval_wait_timeout_then_late_approve_recovers():
    _warm()
    workflow = ApprovalWorkflow(audit_store=_Audit())
    submits = []
    release = threading.Event()

    def runner(bot_id, brief, *, idempotency_key):
        req = workflow.submit("deploy", "ship", bot_id)
        submits.append((bot_id, req.id, idempotency_key))
        deadline = time.time() + 10
        while time.time() < deadline:
            if workflow.status(req.id) == "approved":
                return "approved-work"
            if release.is_set():
                return "released-work"
            time.sleep(0.03)
        raise TimeoutError("approval wait")

    graph = build_preassigned_graph("g-appr-v6", "goal", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}])
    orch = TeamOrchestrator(graph, MEMBERS, runner, lead_id="lead",
                            synthesize=False)
    # Steady-state submit still costs 0.36-0.68s (synchronous
    # push-ledger judging); 1.0s left no margin on a loaded CI
    # runner and the runner had not appended its submit yet.
    # 3.0s keeps the approval-wait timeout semantics (runner
    # waits 10s) with real headroom.
    result = orch.run("g-appr-v6", task_timeout_seconds=3.0)
    assert result["status"] == "failed"
    assert len(submits) == 1 and submits[0][2] == "g-appr-v6:a:1"
    assert [r.id for r in workflow.pending()] == [submits[0][1]]

    # Late approval lands, then the timed-out task is recovered and
    # re-run: it must execute again under a fresh attempt key.
    assert workflow.approve(submits[0][1], "hughes") is not None
    release.set()
    assert graph.reset_timed_out_task("a") is True
    result2 = orch.run("g-appr-v6", task_timeout_seconds=10.0)
    assert result2["status"] == "completed"
    assert result2["items"][0]["output"] in (
        "approved-work", "released-work")
    assert submits[-1][2] == "g-appr-v6:a:2"
    # Second reset is refused: completed is irreversible.
    assert graph.reset_timed_out_task("a") is False


def test_reset_refuses_non_timeout_terminal_and_unknown():
    _warm()
    graph = build_preassigned_graph("g-reset-v6", "goal", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}])
    orch = TeamOrchestrator(
        graph, MEMBERS,
        lambda b, br, *, idempotency_key: (_ for _ in ()).throw(
            RuntimeError("nope")),
        lead_id="lead", synthesize=False, allow_substitute=False)
    assert orch.run("g-reset-v6")["status"] == "failed"
    assert graph.reset_timed_out_task("a") is False
    assert graph.reset_timed_out_task("missing") is False
    assert graph.reset_timed_out_task(None) is False


def test_late_thread_cannot_clobber_recovered_run():
    _warm()
    gate = threading.Event()
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(idempotency_key)
        if len(calls) == 1:
            gate.wait(10)
            return "late-stale"
        return "fresh"

    graph = build_preassigned_graph("g-late-v6", "goal", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}])
    orch = TeamOrchestrator(graph, MEMBERS, runner, lead_id="lead",
                            synthesize=False)
    assert orch.run("g-late-v6",
                    task_timeout_seconds=1.0)["status"] == "failed"
    # Recover while the late thread is still blocked, re-run to
    # completion, then release the late thread: its stale result
    # must not overwrite the recovered run.
    assert graph.reset_timed_out_task("a") is True
    result = orch.run("g-late-v6", task_timeout_seconds=10.0)
    assert result["items"][0]["output"] == "fresh"
    gate.set()
    time.sleep(0.5)
    task = graph.tasks["a"]
    assert task.result == "fresh"
    assert str(task.status).endswith("COMPLETED") or \
        task.status.value == "completed"
