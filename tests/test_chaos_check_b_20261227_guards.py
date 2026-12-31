"""chaos-check-b 20261227 guards: chaos residual judgement.

Chaos-check judged the ledger shape/counts; drill-check-b judged
scenario evidence. Residuals probed in temp only: garbage/reversed
timestamps and a secret-text drill_id/detail/evidence value rode
into the ledger, passed scenarios carried error evidence (failed
ones none), an empty/bogus status list read tier ready, a huge
scenario duration passed the verdict then broke the report judge,
and replaying one report inflated the drill count.
"""
from __future__ import annotations

import json

import pytest

from src.ai.ops_console import OpsStateStore
from src.common.simulation_value import (
    chaos_report_or_none, chaos_verdict_or_none, judged_chaos_history)
from tests.test_chaos_check_20261227_guards import valid_report


@pytest.fixture()
def store(tmp_path):
    return OpsStateStore(tmp_path / "ops.json")


def test_timestamps_and_drill_id_judged(store):
    mutations = []
    r = valid_report(); r["started_at"] = "not-a-time"; mutations.append(r)
    r = valid_report(); r["finished_at"] = "2020-01-01T00:00:00+00:00"
    mutations.append(r)
    r = valid_report(); r["started_at"] = "2026-12-27T00:00:00"
    mutations.append(r)  # naive, emitted shape is tz-aware
    r = valid_report(); r["drill_id"] = "api_" "key=" "sk-l" "ive-" "1234" "56"
    mutations.append(r)
    r = valid_report(); r["drill_id"] = "XYZ"; mutations.append(r)
    for bad in mutations:
        assert chaos_report_or_none(bad) is None
        with pytest.raises(ValueError):
            store.record_chaos_drill(bad)
    assert store.chaos_drill_count() == 0
    assert chaos_report_or_none(valid_report()) is not None


def test_secret_text_never_rides_detail_or_evidence(store):
    mutations = []
    r = valid_report()
    r["scenarios"][0]["detail"] = "api_" "key=" "sk-l" "ive-" "1234" "56"
    mutations.append(r)
    r = valid_report()
    r["scenarios"][0]["evidence"] = {"note": "Bear" "er sk-live-123456"}
    mutations.append(r)
    r = valid_report(failed_id="db_lock")
    r["scenarios"][3]["evidence"] = {"error": "api_" "key=" "sk-l" "ive-" "1234" "56"}
    mutations.append(r)
    for bad in mutations:
        assert chaos_report_or_none(bad) is None
        with pytest.raises(ValueError):
            store.record_chaos_drill(bad)
    assert store.chaos_drill_count() == 0


def test_status_evidence_consistency():
    r = valid_report()
    r["scenarios"][0]["evidence"] = {"error": "boom"}
    assert chaos_report_or_none(r) is None
    r = valid_report()
    r["scenarios"][0]["evidence"] = {}
    assert chaos_report_or_none(r) is None
    r = valid_report(failed_id="db_lock")
    r["scenarios"][3]["evidence"] = {"recovered": True}
    assert chaos_report_or_none(r) is None
    r = valid_report(failed_id="db_lock")
    r["scenarios"][3]["detail"] = "恢复验证通过"
    assert chaos_report_or_none(r) is None
    assert chaos_report_or_none(valid_report(failed_id="db_lock"))


def test_report_verdict_statuses_exact():
    empty = {"error": None, "code": None,
             "counts": {"total": 0, "passed": 0, "failed": 0},
             "tier": "ready"}
    assert chaos_verdict_or_none(empty, "report",
                                 {"statuses": []}) is None
    bogus = {"error": None, "code": None,
             "counts": {"total": 4, "passed": 3, "failed": 1},
             "tier": "degraded"}
    assert chaos_verdict_or_none(
        bogus, "report",
        {"statuses": ["passed", "passed", "passed", "bogus"]}) is None
    good = {"error": None, "code": None,
            "counts": {"total": 4, "passed": 4, "failed": 0},
            "tier": "ready"}
    assert chaos_verdict_or_none(good, "report",
                                 {"statuses": ["passed"] * 4})


def test_scenario_verdict_bounds():
    base = {"error": None, "code": None, "status": "passed",
            "detail_source": "default", "error_keep": 0,
            "duration_ms": 5}
    params = {"failed": False, "detail_present": False,
              "error_len": 0, "elapsed_ms": "5"}
    assert chaos_verdict_or_none(base, "scenario", params)
    huge = {**base, "duration_ms": 10 ** 15}
    assert chaos_verdict_or_none(
        huge, "scenario", {**params, "elapsed_ms": "1e15"}) is None
    assert chaos_verdict_or_none(
        base, "scenario", {**params, "failed": "false"}) is None
    assert chaos_verdict_or_none(
        base, "scenario", {**params, "error_len": -1}) is None


def test_replayed_report_does_not_inflate_count(store):
    report = valid_report()
    store.record_chaos_drill(report)
    store.record_chaos_drill(report)
    assert store.chaos_drill_count() == 1
    rows = [valid_report(), valid_report(),
            valid_report(drill_id="b" * 16)]
    assert len(judged_chaos_history(rows)) == 2
    store.path.write_text(json.dumps({"chaos_drills": rows}),
                          encoding="utf-8")
    assert store.chaos_drill_count() == 2
    assert store.last_chaos_drill()["drill_id"] == "b" * 16
