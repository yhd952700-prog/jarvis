"""Chaos drill judgement sole authority is the TS core (161A)."""
from __future__ import annotations

import pytest

from src.dual_engine import chaos_drill_judgement as contract
from src.reliability import chaos_drill


def test_chaos_drill_judged_by_ts_core():
    report = chaos_drill.run_chaos_drill()
    assert report["counts"] == {"total": 4, "passed": 4, "failed": 0}
    assert report["tier"] == "ready"
    assert [s["id"] for s in report["scenarios"]] == \
        list(chaos_drill.SCENARIO_IDS)


def test_failed_scenario_error_truncated_and_tier_degraded(monkeypatch):
    def boom(_root):
        raise RuntimeError("x" * 500)

    monkeypatch.setattr(chaos_drill, "_DRILLS", [
        ("process_kill", "杀进程恢复", boom),
        ("network_outage", "断网恢复",
         lambda _root: {"detail": "ok", "recovered": True}),
    ])
    report = chaos_drill.run_chaos_drill()
    assert report["counts"] == {"total": 2, "passed": 1, "failed": 1}
    assert report["tier"] == "degraded"
    failed = report["scenarios"][0]
    assert failed["status"] == "failed"
    assert len(failed["evidence"]["error"]) == 300
    assert failed["detail"] == "演练未通过，见 evidence.error"


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        chaos_drill.run_chaos_drill()
