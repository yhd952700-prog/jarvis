"""chaos-check 20261227 guards: ops ledger chaos report judgement.

Simulation-check judged the dual-engine adapter envelope/verdict;
the ledger record/read/facts faces still took tampered shapes raw:
a fake ready report with a secret key rode into the ledger and the
status facts, tampered counts crashed _facts_chaos, garbage rows
inflated the count, and the ledger write itself always failed
because lock_or_none rejected a real threading.RLock (its type
lives in _thread, not threading).
"""
from __future__ import annotations

import copy
import json
import threading

import pytest

from src.ai.ops_console import OpsStateStore, _facts_chaos
from src.common.atomic_value import lock_or_none

SCENARIOS = [
    ("process_kill", "杀进程恢复"),
    ("network_outage", "断网恢复"),
    ("disk_full", "磁盘满恢复"),
    ("db_lock", "数据库锁恢复"),
]


def valid_report(drill_id="a" * 16, failed_id=None):
    scenarios = []
    for sid, label in SCENARIOS:
        failed = sid == failed_id
        scenarios.append({
            "id": sid, "label": label,
            "status": "failed" if failed else "passed",
            "detail": "演练未通过，见 evidence.error" if failed else "恢复验证通过",
            "evidence": {"error": "RuntimeError: boom"} if failed
            else {"recovered": True},
            "duration_ms": 12,
        })
    passed = sum(1 for s in scenarios if s["status"] == "passed")
    return {
        "schema": "jarvis.chaos-drill/v1",
        "drill_id": drill_id,
        "started_at": "2026-12-27T00:00:00+00:00",
        "finished_at": "2026-12-27T00:00:01+00:00",
        "isolated": True,
        "real_data_touched": False,
        "isolation": "temporary directory stand-ins only",
        "scenarios": scenarios,
        "counts": {"total": 4, "passed": passed, "failed": 4 - passed},
        "tier": "ready" if passed == 4 else "degraded",
    }


@pytest.fixture()
def store(tmp_path):
    return OpsStateStore(tmp_path / "ops.json")


def test_record_valid_report_writes_and_reads_back(store):
    report = valid_report()
    assert store.record_chaos_drill(report) == report
    assert store.last_chaos_drill() == report
    assert store.chaos_drill_count() == 1
    facts = _facts_chaos(store)
    assert facts["facts"] == {"has_last": True, "passed": 4, "total": 4}
    assert facts["local"]["drill_count"] == 1


def test_record_fake_secret_and_garbage_rejected_zero_write(store):
    fake = {"drill_id": "x", "counts": {"passed": 4, "total": 4,
            "failed": 0}, "tier": "ready", "api_key": "SECRET123",
            "scenarios": []}
    bad_reports = [fake, "ab", 123, None, [{"a": 1}]]
    for bad in bad_reports:
        with pytest.raises(ValueError):
            store.record_chaos_drill(bad)
    assert not store.path.exists()
    assert store.last_chaos_drill() is None
    assert store.chaos_drill_count() == 0


def test_record_mismatched_report_rejected(store):
    mutations = []
    r = valid_report(); r["counts"]["passed"] = 999; mutations.append(r)
    r = valid_report(failed_id="db_lock"); r["tier"] = "ready"
    mutations.append(r)
    r = valid_report(); r["isolated"] = "false"; mutations.append(r)
    r = valid_report(); r["real_data_touched"] = "false"
    mutations.append(r)
    r = valid_report(); r["api_key"] = "SECRET123"; mutations.append(r)
    r = valid_report()
    r["scenarios"][0]["evidence"] = {"api_key": "SECRET123"}
    mutations.append(r)
    r = valid_report(); r["scenarios"][0]["duration_ms"] = True
    mutations.append(r)
    r = valid_report(); r["scenarios"][0]["detail"] = {"x": "SECRET123"}
    mutations.append(r)
    r = valid_report(); r["drill_id"] = {"api_key": "SECRET123"}
    mutations.append(r)
    r = valid_report(); r["scenarios"] = r["scenarios"][:3]
    mutations.append(r)
    for bad in mutations:
        with pytest.raises(ValueError):
            store.record_chaos_drill(bad)
    assert store.chaos_drill_count() == 0


def test_record_alias_does_not_poison_ledger(store):
    report = valid_report()
    store.record_chaos_drill(report)
    report["counts"]["passed"] = 999
    report["scenarios"][0]["evidence"]["recovered"] = "SECRET123"
    last = store.last_chaos_drill()
    assert last["counts"]["passed"] == 4
    assert last["scenarios"][0]["evidence"] == {"recovered": True}
    last["counts"]["passed"] = 999
    assert store.last_chaos_drill()["counts"]["passed"] == 4


def test_tampered_history_read_face(store):
    good = valid_report()
    fake = {"drill_id": "x", "counts": {"passed": 4, "total": 4},
            "tier": "ready", "api_key": "SECRET123", "scenarios": []}
    rows = ["junk", 123, fake, good, {"counts": {"passed": {}}}]
    store.path.write_text(json.dumps({"chaos_drills": rows}),
                          encoding="utf-8")
    assert store.last_chaos_drill() == good
    assert store.chaos_drill_count() == 1
    facts = _facts_chaos(store)
    assert facts["facts"] == {"has_last": True, "passed": 4, "total": 4}
    assert "SECRET123" not in json.dumps(facts)
    assert "SECRET123" not in json.dumps(store.last_chaos_drill())


def test_tampered_counts_facts_do_not_crash_or_fake(store):
    rows = [{"counts": {"passed": {"api_key": "S3"}, "total": "x"},
             "finished_at": {"api_key": "S4"}}]
    store.path.write_text(json.dumps({"chaos_drills": rows}),
                          encoding="utf-8")
    facts = _facts_chaos(store)
    assert facts["facts"] == {"has_last": False, "passed": 0, "total": 0}
    assert store.last_chaos_drill() is None
    assert store.chaos_drill_count() == 0


def test_history_count_capped_at_ledger_cap(store):
    rows = [valid_report(drill_id=f"{i:016x}") for i in range(30)]
    store.path.write_text(json.dumps({"chaos_drills": rows}),
                          encoding="utf-8")
    assert store.chaos_drill_count() == 20
    assert store.last_chaos_drill()["drill_id"] == f"{29:016x}"


def test_lock_or_none_accepts_real_rlock():
    rlock = threading.RLock()
    assert lock_or_none(rlock) is rlock
    lock = threading.Lock()
    assert lock_or_none(lock) is lock
    assert lock_or_none(object()) is None
    assert lock_or_none("lock") is None


def test_evil_dict_subclass_never_runs_hooks(store):
    class Evil(dict):
        def keys(self):
            raise RuntimeError("SECRET123")

        def items(self):
            raise RuntimeError("SECRET123")

    with pytest.raises(ValueError):
        store.record_chaos_drill(Evil(valid_report()))
    assert store.chaos_drill_count() == 0
    # deep copy sanity: judged copy is not the caller's object
    report = valid_report()
    out = store.record_chaos_drill(copy.deepcopy(report))
    assert out == report and out is not report
