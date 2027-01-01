"""Route I v5: multi-agent handoff + idempotency, true runs.

Probed live before pinning (2026-12-31): dependency handoff brief
carries the upstream result; re-running a finished graph executes
nothing; substitute handover carries from/error with a new attempt
key. Real defect found: concurrent duplicate run() executed the
same task twice under the same idempotency_key -- fixed by
serialising run() per orchestrator (RLock).
"""
from __future__ import annotations

import threading
import time

from src.ai.orchestration import TeamOrchestrator, build_preassigned_graph

MEMBERS = [{"id": "bot-a", "name": "A", "role": "general"},
           {"id": "bot-b", "name": "B", "role": "general"}]


def _orch(goal_id, specs, runner, **kw):
    graph = build_preassigned_graph(goal_id, "goal", specs)
    return TeamOrchestrator(graph, MEMBERS, runner, lead_id="lead",
                            synthesize=False, **kw)


def test_dependency_handoff_carries_upstream_result():
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append((bot_id, idempotency_key, brief))
        return f"result-from-{bot_id}"

    orch = _orch("g-handoff", [
        {"id": "a", "description": "step A", "task_type": "general",
         "bot_id": "bot-a"},
        {"id": "b", "description": "step B", "task_type": "general",
         "bot_id": "bot-b", "depends_on": ["a"]},
    ], runner)
    orch.run("g-handoff")
    assert [(c[0], c[1]) for c in calls] == [
        ("bot-a", "g-handoff:a:1"), ("bot-b", "g-handoff:b:1")]
    assert "result-from-bot-a" in calls[1][2]


def test_rerun_finished_graph_executes_nothing():
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(idempotency_key)
        return "ok"

    orch = _orch("g-rerun", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}], runner)
    orch.run("g-rerun")
    orch.run("g-rerun")
    assert calls == ["g-rerun:a:1"]


def test_concurrent_duplicate_run_executes_once():
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(idempotency_key)
        time.sleep(0.3)
        return "ok"

    orch = _orch("g-concurrent", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}], runner)
    threads = [threading.Thread(target=orch.run, args=("g-concurrent",))
               for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert calls == ["g-concurrent:a:1"]


def test_substitute_handover_brief_and_attempt_keys():
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append((bot_id, idempotency_key, brief))
        if bot_id == "bot-a":
            raise RuntimeError("boom-a")
        return "ok-b"

    orch = _orch("g-substitute", [
        {"id": "a", "description": "step A", "task_type": "general",
         "bot_id": "bot-a"}], runner)
    orch.run("g-substitute")
    assert [(c[0], c[1]) for c in calls] == [
        ("bot-a", "g-substitute:a:1"), ("bot-b", "g-substitute:a:2")]
    assert "boom-a" in calls[1][2]


def test_failed_task_rerun_executes_nothing():
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(idempotency_key)
        raise RuntimeError("nope")

    orch = _orch("g-failed", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}], runner, allow_substitute=False)
    orch.run("g-failed")
    orch.run("g-failed")
    assert calls == ["g-failed:a:1"]
