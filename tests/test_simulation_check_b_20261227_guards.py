"""simulation-check-b 20261227 guards: scenario emit-shape residuals.

simulation-check judged the adapter envelope/verdict, chaos-check-b
the report stamps/consistency, drill-check-b evidence judgement.
Residuals probed in temp only: a drill fn returning empty evidence
(or detail only, or an error key) read passed, then the report
judge rejected the whole report and recording crashed instead of
failing one scene; an exception message with newline/control
chars rode into evidence.error and likewise lost the whole
report; replaying one report stored a duplicate ledger row.
"""
from __future__ import annotations

import json

from src.ai.ops_console import OpsStateStore
from src.common.simulation_value import (
    CHAOS_SCENARIOS, chaos_report_or_none)
from src.reliability.chaos_drill import _scenario
from tests.test_chaos_check_20261227_guards import valid_report


def _report_from(scenarios):
    passed = sum(s["status"] == "passed" for s in scenarios)
    return {
        "schema": "jarvis.chaos-drill/v1",
        "drill_id": "0123456789abcdef",
        "started_at": "2026-12-27T00:00:00+00:00",
        "finished_at": "2026-12-27T00:00:01+00:00",
        "isolated": True, "real_data_touched": False,
        "isolation": "temporary directory stand-ins only",
        "scenarios": scenarios,
        "counts": {"total": 4, "passed": passed,
                   "failed": 4 - passed},
        "tier": "ready" if passed == 4 else "degraded"}


def _four(tmp_path, fns):
    out = []
    for fn, (sid, label) in zip(fns, CHAOS_SCENARIOS):
        out.append(_scenario(sid, label, fn, tmp_path))
    return out


def _good(_p):
    return {"detail": "ok", "recovered": True}


def test_empty_or_error_evidence_fails_one_scene(tmp_path):
    for bad in (lambda p: {}, lambda p: {"detail": "only"},
                lambda p: {"error": "boom", "x": 1}):
        scenarios = _four(tmp_path, [bad, _good, _good, _good])
        assert scenarios[0]["status"] == "failed"
        assert set(scenarios[0]["evidence"]) == {"error"}
        # the whole report still judges; one scene fails, not all
        assert chaos_report_or_none(
            _report_from(scenarios)) is not None


def test_control_chars_in_error_never_lose_report(tmp_path):
    def boom(_p):
        raise RuntimeError("line1\nline2\ttab\x00ctrl")

    scenarios = _four(tmp_path, [boom, _good, _good, _good])
    assert scenarios[0]["status"] == "failed"
    error = scenarios[0]["evidence"]["error"]
    assert all(ord(ch) >= 32 and ord(ch) != 127 for ch in error)
    assert "line1" in error and "line2" in error
    assert chaos_report_or_none(_report_from(scenarios)) is not None


def test_empty_detail_reads_default(tmp_path):
    scenarios = _four(
        tmp_path,
        [lambda p: {"detail": "", "x": 1}, _good, _good, _good])
    assert scenarios[0]["status"] == "passed"
    assert scenarios[0]["detail"] == "恢复验证通过"
    assert chaos_report_or_none(_report_from(scenarios)) is not None


def test_record_replay_stores_no_duplicate(tmp_path):
    store = OpsStateStore(tmp_path / "ops.json")
    report = valid_report()
    store.record_chaos_drill(report)
    store.record_chaos_drill(report)
    store.record_chaos_drill(report)
    raw = json.loads((tmp_path / "ops.json").read_text())
    assert len(raw["chaos_drills"]) == 1
    assert store.chaos_drill_count() == 1
