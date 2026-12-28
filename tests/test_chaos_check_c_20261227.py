"""chaos-check-c guards: residual exact/secret/consistency shapes.

Chaos a/b, drill a/b/c and simulation a/b/c judged the ledger
shape, status/evidence consistency, invisible text, garbage
limits, future stamps and history order. Residuals probed in
temp only: a secret split by a variation selector / combining
mark / NBSP rode detail/evidence/error text, shadow secret and
error evidence keys passed, evil keys/values crashed the report
and verdict judges, inf and non-canonical numeric facts read
ok, ancient/non-emitted stamps rode, and history cap/dedupe
selected by stored position instead of finished_at (an
out-of-order newest drill dropped, an older replay copy won).
"""
from __future__ import annotations


from src.ai.ops_console import OpsStateStore
from src.common import simulation_value as sv
from tests.test_chaos_check_20261227_guards import valid_report

SECRET = "sk-" + "live-" + "1234567890abcdef"


class EvilStr(str):
    def __eq__(self, other):
        raise AssertionError("evil eq hook ran")
    __hash__ = str.__hash__


class EvilObj:
    def __eq__(self, other):
        raise AssertionError("evil eq hook ran")
    __hash__ = object.__hash__


def test_secret_split_by_invisible_or_space_never_rides():
    for ins in ("\ufe0f", "\u0301", "\u00a0", "\u200d", " "):
        split = SECRET[:3] + ins + SECRET[3:]
        assert sv.chaos_text_or_none("note " + split, 512) is None
        assert sv.chaos_evidence_or_none({"note": split}) is None
        assert SECRET[:3] not in sv.chaos_error_text("boom " + split)
    # Legitimate text (emoji variation selector, ZWNJ name) stays.
    assert sv.chaos_text_or_none("恢复验证通过 ❤️", 512) is not None
    assert sv.chaos_error_text("plain boom") == "plain boom"


def test_shadow_secret_and_error_keys_rejected():
    for key in ("api\u200dkey", "api key", "pass\u200dword",
                "tok en", "api\u0301key"):
        assert sv.chaos_evidence_or_none({key: "x"}) is None, key
    for key in ("error\u200d", "Error", "error "):
        assert sv.chaos_passed_evidence_or_none({key: "boom"}) is None
    report = valid_report()
    report["scenarios"][0]["evidence"] = {"error\u200d": "boom"}
    assert sv.chaos_report_or_none(report) is None
    report = valid_report()
    report["scenarios"][0]["detail"] = \
        "演练未通过，见 evidence\u200d.error"
    assert sv.chaos_report_or_none(report) is None
    assert sv.chaos_passed_evidence_or_none({"recovered": True})


def test_evil_keys_and_values_fail_closed_not_crash():
    mutations = []
    r = valid_report()
    r[EvilStr("schema")] = r.pop("schema"); mutations.append(r)
    r = valid_report()
    r["scenarios"][0][EvilStr("id")] = \
        r["scenarios"][0].pop("id"); mutations.append(r)
    r = valid_report()
    r["counts"][EvilStr("total")] = r["counts"].pop("total")
    mutations.append(r)
    for field in ("schema", "tier", "isolation"):
        r = valid_report(); r[field] = EvilObj(); mutations.append(r)
    for field in ("id", "label", "status"):
        r = valid_report()
        r["scenarios"][0][field] = EvilObj(); mutations.append(r)
    for bad in mutations:
        assert sv.chaos_report_or_none(bad) is None
    ok_verdict = {"error": None, "code": None, "ok": True,
                  "failure": None, "error_kind": None}
    assert sv.chaos_verdict_or_none(
        {**ok_verdict, "failure": EvilObj()},
        "spawn_ready", {"ready_present": True}) is None
    assert sv.chaos_verdict_or_none(
        ok_verdict, "spawn_ready",
        {EvilStr("ready_present"): True}) is None
    assert sv.chaos_verdict_or_none(
        {"error": None, "code": None, "status": EvilObj(),
         "detail_source": "default", "error_keep": 0,
         "duration_ms": 1},
        "scenario",
        {"failed": False, "detail_present": False,
         "error_len": 0, "elapsed_ms": "1"}) is None
    assert sv.chaos_verdict_or_none(
        {"error": None, "code": None,
         "counts": {EvilStr("total"): 1, "passed": 1, "failed": 0},
         "tier": "ready"},
        "report", {"statuses": ["passed"]}) is None
    assert sv.chaos_report_or_none(valid_report()) is not None


def test_numeric_facts_canonical_and_finite():
    ok_verdict = {"error": None, "code": None, "ok": True,
                  "failure": None, "error_kind": None}
    bad_process = [
        {"before": {"kind": "float", "num": "inf"},
         "after": {"kind": "float", "num": "inf"}},
        {"before": {"kind": "int", "num": "١"},
         "after": {"kind": "int", "num": "٢"}},
        {"before": {"kind": "int", "num": " 1_0 "},
         "after": {"kind": "int", "num": "11"}},
        {"before": {"kind": "bool", "num": "999"},
         "after": {"kind": "int", "num": "1000"}},
        {"before": {"kind": "float", "num": "9" * 100000},
         "after": {"kind": "float", "num": "9" * 100000}},
        {"before": {"kind": "int", "num": "1", "extra": 1},
         "after": {"kind": "int", "num": "2"}},
    ]
    for params in bad_process:
        assert sv.chaos_verdict_or_none(
            dict(ok_verdict), "process_count", params) is None
    for rows in ({"kind": "int", "num": "٢"},
                 {"kind": "int", "num": " 2 "},
                 {"kind": "float", "num": "inf"}):
        assert sv.chaos_verdict_or_none(
            dict(ok_verdict), "db_recovered",
            {"rows": rows, "integrity_ok": True}) is None
    # Producer shapes still pass: str(int) and repr(float) facts.
    assert sv.chaos_verdict_or_none(
        dict(ok_verdict), "process_count",
        {"before": {"kind": "int", "num": "1"},
         "after": {"kind": "int", "num": "2"}}) is not None
    assert sv.chaos_verdict_or_none(
        dict(ok_verdict), "db_recovered",
        {"rows": {"kind": "int", "num": "2"},
         "integrity_ok": True}) is not None


def test_stamps_emitted_shape_and_not_ancient():
    for started, finished in (
            ("0001-01-01T00:00:00+00:00",
             "0001-01-01T00:00:01+00:00"),
            ("1999-12-31T23:59:59+00:00",
             "2000-01-01T00:00:00+00:00"),
            ("2026-12-27 00:00:00+00:00",
             "2026-12-27 00:00:01+00:00"),
            ("20261227T000000+00:00", "20261227T000001+00:00"),
            ("2026-12-27T00:00:00Z", "2026-12-27T00:00:01Z"),
            ("2026-12-27T09:00:00+09:00",
             "2026-12-27T09:00:01+09:00")):
        report = valid_report()
        report["started_at"] = started
        report["finished_at"] = finished
        assert sv.chaos_report_or_none(report) is None, started
    assert sv.chaos_report_or_none(valid_report()) is not None


def _timed_report(index):
    report = valid_report(drill_id=f"{index:016x}")
    report["started_at"] = f"2026-12-27T{index:02d}:00:00+00:00"
    report["finished_at"] = f"2026-12-27T{index:02d}:00:01+00:00"
    return report


def test_history_cap_and_dedupe_by_finished_at(tmp_path):
    rows = [_timed_report(i) for i in range(21)]
    history = sv.judged_chaos_history([rows[20]] + rows[:20])
    assert len(history) == 20
    assert history[-1]["drill_id"] == rows[20]["drill_id"]
    assert rows[0]["drill_id"] not in {
        row["drill_id"] for row in history}
    newer = _timed_report(5)
    newer["drill_id"] = "a" * 16
    newer["scenarios"][0]["detail"] = "newer copy"
    older = valid_report()
    older["scenarios"][0]["detail"] = "older copy"
    history = sv.judged_chaos_history([newer, older])
    assert len(history) == 1
    assert history[0]["scenarios"][0]["detail"] == "newer copy"
    # Recording an old replay into a full ledger evicts the
    # replay/oldest, never a newer drill.
    store = OpsStateStore(tmp_path / "ops.json")
    for row in rows[1:]:
        store.record_chaos_drill(row)
    store.record_chaos_drill(rows[0])
    assert store.chaos_drill_count() == 20
    assert store.last_chaos_drill()["drill_id"] == \
        rows[20]["drill_id"]
    stored_ids = {row["drill_id"] for row in
                  sv.judged_chaos_history(
                      store._load().get("chaos_drills"))}
    assert rows[0]["drill_id"] not in stored_ids
    assert rows[1]["drill_id"] in stored_ids
