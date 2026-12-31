"""V3-V10 收口分片A：扩编预算动态帽差分/负测 + 主动盯守计数面。"""
from __future__ import annotations

import os
import shutil
import time

import pytest


class _SlowProvider:
    def generate_with_retry(self, prompt, **kwargs):
        time.sleep(0.8)
        return "done"


def _service(tmp_path, cap_provider):
    from src.ai.team_service import TeamService
    from src.ai.team_store import TeamStore

    store = TeamStore(str(tmp_path / "team.db"))
    return TeamService(provider=_SlowProvider(), store=store,
                       budget_cap_provider=cap_provider), store


def _wait_done(store, task_id, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        record = store.get_task(task_id)
        if record["status"] in ("done", "failed", "needs_model"):
            return record
        time.sleep(0.05)
    return store.get_task(task_id)


def test_budget_tight_cap1_no_scale_out(tmp_path):
    """预算紧（帽=1）：首名忙时拒绝扩编，不抢占；formation 报动态帽。"""
    service, store = _service(tmp_path, lambda: (1, "hard_stop"))
    first = service.dispatch("p1", "researcher", "慢活")
    assert first["status"] == "accepted"
    over = service.dispatch("p1", "researcher", "第二件")
    assert over["status"] == "failed" and "no available" in over["error"]
    formation = service.team_formation()
    assert formation["roles"]["researcher"]["cap"] == 1
    assert formation["roles"]["researcher"]["members"] == 1
    assert formation["budget_state"] == "hard_stop"
    assert _wait_done(store, first["task_id"])["status"] == "done"


def test_budget_warning_cap2_scales_to_two(tmp_path):
    """预算预警（帽=2）：可扩编到 2，第三件拒绝。"""
    service, store = _service(tmp_path, lambda: (2, "warning"))
    accepted = [service.dispatch("p1", "researcher", f"慢活{i}")
                for i in range(2)]
    assert all(r["status"] == "accepted" for r in accepted)
    assert len({r["agent_id"] for r in accepted}) == 2
    over = service.dispatch("p1", "researcher", "第三件")
    assert over["status"] == "failed"
    assert service.team_formation()["budget_state"] == "warning"
    for r in accepted:
        assert _wait_done(store, r["task_id"])["status"] == "done"


def test_budget_cap_mapping_uses_ts_verdict_only(monkeypatch):
    """映射只认 TS 引擎 verdict：warning->2 / hard_stop->1 / 引擎挂->1。"""
    import src.gateway.a3s as a3s
    import src.integrations.paperclip.budget_policy as bp
    from src.ai.team_service import _budget_dynamic_cap

    monkeypatch.setattr(a3s, "load_state",
                        lambda: {"owner_cap": {"cap_usd": 10.0, "owner": "o1"}})
    monkeypatch.setattr(a3s, "owner_monthly_cost",
                        lambda owner: {"cost": 9.0, "unknown_models": []})

    class _V:
        def __init__(self, status, blocked=False):
            self.status = bp.BudgetStatus(status)
            self.unpriced_usage_blocked = blocked

    monkeypatch.setattr(bp, "evaluate_usd_budget",
                        lambda **kw: _V("warning"))
    assert _budget_dynamic_cap() == (2, "warning")
    monkeypatch.setattr(bp, "evaluate_usd_budget",
                        lambda **kw: _V("hard_stop"))
    assert _budget_dynamic_cap() == (1, "hard_stop")
    monkeypatch.setattr(bp, "evaluate_usd_budget",
                        lambda **kw: _V("ok", blocked=True))
    assert _budget_dynamic_cap()[0] == 1

    def _boom(**kw):
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(bp, "evaluate_usd_budget", _boom)
    assert _budget_dynamic_cap() == (1, "unavailable")


def test_budget_unconfigured_no_engine_call(monkeypatch):
    import src.gateway.a3s as a3s
    from src.ai.team_service import MAX_MEMBERS_PER_ROLE, _budget_dynamic_cap

    monkeypatch.setattr(a3s, "load_state", lambda: {"owner_cap": {}})
    assert _budget_dynamic_cap() == (MAX_MEMBERS_PER_ROLE, "unconfigured")


def test_goal_watch_counts_count_only():
    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    from src.ai.bot_patrol import goal_watch_counts
    from src.dual_engine.bot_patrol import oneshot_client

    now = 1_000_000.0
    goals = [
        {"goal_id": "g1", "state": "completed", "due_at": 1.0},
        {"goal_id": "g2", "state": "running", "due_at": now - 5},
        {"goal_id": "g3", "state": "running", "last_progress_at": now - 90000},
        {"goal_id": "g4", "state": "running", "last_progress_at": now - 60},
    ]
    counts = goal_watch_counts(goals, now=now, client=oneshot_client())
    assert counts == {"total": 4, "overdue": 1, "stalled": 1, "ok": 1,
                      "terminal": 1, "error": 0}


def test_goal_watch_endpoint_member_gate(monkeypatch):
    """非根 viewer 404（不透露）；根 viewer 只回计数。"""
    from fastapi import HTTPException

    import src.ai.bot_patrol as patrol
    from src.gateway.ai_management import GoalViewer, proactive_goal_watch

    monkeypatch.setattr(patrol, "goal_watch_counts",
                        lambda: {"total": 1, "overdue": 1, "stalled": 0,
                                 "ok": 0, "terminal": 0, "error": 0})

    member = GoalViewer(principal="m1", subtree=("m1",), is_root=False)
    root = GoalViewer(principal="r1", subtree=("r1",), is_root=True)
    with pytest.raises(HTTPException) as exc:
        proactive_goal_watch(viewer=member)
    assert exc.value.status_code == 404
    assert proactive_goal_watch(viewer=root)["counts"]["overdue"] == 1
