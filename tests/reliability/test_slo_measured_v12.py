"""Route J v12: SLO measured true runs (approval + orchestration).

Measured live 2026-12-31 on this host (warm): approval decide
p50 5ms / p95 6ms; approval submit p50 ~595ms (push-ledger
full-file judging on the production ledger -- recorded, budget
below is a regression ceiling, not a claim of health);
orchestration trivial task warm p50 174ms / p95 182ms, cold
first run ~3.5s; approval-wait timeout returns at the timeout
bound instead of waiting for the late thread. Budgets are
ceilings with headroom for CI runners; exceeding one is a real
regression signal, not a target.
"""
from __future__ import annotations

import time

from src.ai.approval import ApprovalWorkflow
from src.ai.orchestration import TeamOrchestrator, build_preassigned_graph
from src.common.percentile import percentile

MEMBERS = [{"id": "bot-a", "name": "A", "role": "general"}]


class _Audit:
    def log_event(self, **kw):
        pass


def _p95(values):
    return percentile(sorted(values), 95, method="higher")


def test_approval_decide_slo_p95():
    workflow = ApprovalWorkflow(audit_store=_Audit())
    latencies = []
    for i in range(15):
        req = workflow.submit(f"slo-{i}", "act", "bot-a")
        start = time.perf_counter()
        assert workflow.approve(req.id, "hughes") is not None
        latencies.append((time.perf_counter() - start) * 1000)
    assert _p95(latencies) < 100.0, latencies


def test_orchestration_warm_slo_p95():
    def run_once(index):
        graph = build_preassigned_graph(f"g-slo-{index}", "goal", [
            {"id": "a", "description": "s", "task_type": "general",
             "bot_id": "bot-a"}])
        orch = TeamOrchestrator(
            graph, MEMBERS, lambda b, br, *, idempotency_key: "ok",
            lead_id="lead", synthesize=False)
        start = time.perf_counter()
        result = orch.run(f"g-slo-{index}")
        elapsed = (time.perf_counter() - start) * 1000
        assert result["status"] == "completed"
        return elapsed

    run_once("warm")
    latencies = [run_once(i) for i in range(10)]
    assert _p95(latencies) < 1000.0, latencies


def test_timeout_returns_at_bound_not_late_thread():
    graph = build_preassigned_graph("g-slo-timeout", "goal", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}])
    orch = TeamOrchestrator(
        graph, MEMBERS,
        lambda b, br, *, idempotency_key: time.sleep(5) or "late",
        lead_id="lead", synthesize=False)
    # Warm cold paths first so the bound measures timeout handling.
    warm = build_preassigned_graph("g-slo-warm", "goal", [
        {"id": "a", "description": "s", "task_type": "general",
         "bot_id": "bot-a"}])
    TeamOrchestrator(warm, MEMBERS,
                     lambda b, br, *, idempotency_key: "ok",
                     lead_id="lead", synthesize=False).run("g-slo-warm")
    start = time.perf_counter()
    result = orch.run("g-slo-timeout", task_timeout_seconds=1.0)
    elapsed = time.perf_counter() - start
    assert result["status"] == "failed"
    assert elapsed < 3.0, elapsed
