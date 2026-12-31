"""drill-check-c guards: residual drill shapes fail closed."""
from src.common.restore_value import (
    clean_drill_record, judged_drill_cache_hit,
    judged_drill_evidence_ok, judged_drill_history)
from src.common.simulation_value import (
    CHAOS_SCENARIOS, chaos_error_text, chaos_evidence_or_none,
    chaos_report_or_none, chaos_text_or_none)

SECRET = "sk-live-1234567890abcdef"
AT = "2026-12-27T00:00:00Z"
STATUS = {"backup_files": 1, "databases": 1, "integrity_ok": 1,
          "last_drill_ok": True}


def test_cache_huge_int_no_crash():
    assert judged_drill_cache_hit((10 ** 400, STATUS), 100.0) is None
    assert judged_drill_cache_hit((100.0, STATUS), 10 ** 400) is None
    assert judged_drill_cache_hit((100.0, STATUS), 110.0) == STATUS


def test_record_ok_requires_consistent_counts():
    base = {"ok": True, "backup_id": "b1", "restored_files": 2,
            "restored_bytes": 10}
    assert clean_drill_record(base, at=AT)["ok"] is True
    for bad in ({"restored_files": 0}, {"restored_files": None},
                {"restored_bytes": None}, {"backup_id": None},
                {"restored_files": 2 ** 63 - 1}):
        row = clean_drill_record({**base, **bad}, at=AT)
        assert row["ok"] is False, bad
    assert clean_drill_record(base, at="9999-01-01T00:00:00Z")["ok"] is False


def test_history_dedupes_replay_and_orders():
    row = {"at": AT, "ok": True, "backup_id": "b1",
           "restored_files": 1, "restored_bytes": 1}
    assert len(judged_drill_history([dict(row) for _ in range(50)])) == 1
    out = judged_drill_history([
        dict(row, at="2026-12-27T02:00:00Z"),
        dict(row, at="2026-12-26T02:00:00Z")])
    assert [r["at"] for r in out] == [
        "2026-12-26T02:00:00Z", "2026-12-27T02:00:00Z"]


def test_evidence_extra_secret_and_shadow_names():
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "at": AT}) is True
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "detail": SECRET}}}) is False
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "token": SECRET}) is False
    assert judged_drill_evidence_ok({"checks": {
        "cafe\u0301": {"ok": True}, "caf\u00e9": {"ok": True}}}) is False
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "at": "9999-01-01"}) is False
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "at": "banana"}) is False


def test_chaos_text_evidence_error_bounds():
    for bad in ("ok\u202eevil", "a\u034f", "a\u200b", "a\ufdd0",
                "a\u2028b"):
        assert chaos_text_or_none(bad, 512) is None, repr(bad)
    assert chaos_text_or_none("恢复验证通过", 512) == "恢复验证通过"
    assert chaos_text_or_none("ok", "x") is None
    assert chaos_text_or_none("x" * 100000, 10 ** 30) is None
    assert chaos_evidence_or_none({"x": 1e308}) is None
    assert chaos_evidence_or_none({"a": 1, "a ": 2}) is None
    assert chaos_evidence_or_none({"cafe\u0301": 1, "caf\u00e9": 2}) is None
    err = chaos_error_text(SECRET + " " + "x" * 100000)
    assert SECRET not in err and len(err) <= 512


def _report(started, finished, duration):
    scenarios = [{
        "id": sid, "label": label, "status": "passed",
        "detail": "ok", "evidence": {"x": True},
        "duration_ms": duration} for sid, label in CHAOS_SCENARIOS]
    return {"schema": "jarvis.chaos-drill/v1",
            "drill_id": "0123456789abcdef",
            "started_at": started, "finished_at": finished,
            "isolated": True, "real_data_touched": False,
            "isolation": "temporary directory stand-ins only",
            "scenarios": scenarios,
            "counts": {"total": 4, "passed": 4, "failed": 0},
            "tier": "ready"}


def test_chaos_report_future_and_duration_consistency():
    ok = _report("2026-12-27T00:00:00+00:00",
                 "2026-12-27T00:00:04+00:00", 1000)
    assert chaos_report_or_none(ok) is not None
    future = _report("9999-01-01T00:00:00+00:00",
                     "9999-01-01T00:00:04+00:00", 1000)
    assert chaos_report_or_none(future) is None
    inflated = _report("2026-12-27T00:00:00+00:00",
                       "2026-12-27T00:00:01+00:00", 3600000)
    assert chaos_report_or_none(inflated) is None
