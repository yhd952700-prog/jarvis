"""intel-check-b guard: verdict refill fail-closed (changes/capabilities/scheduling)."""
from datetime import datetime, timezone

import pytest

SECRET = "sk-secretvalue123456"


class Fake:
    def __init__(self, ret):
        self.ret = ret

    def call(self, method, space, params):
        return self.ret


def test_change_decision_refill_judged():
    from src.intel.changes import detect_change

    base = {"changed": False, "first_capture": False,
            "previous_version": "v1", "current_version": "v1",
            "previous_commit": None, "current_commit": "abc",
            "reason": "version_unchanged"}
    ok = detect_change({"version": "v1"}, "v1", "abc",
                       current_available=True,
                       client=Fake({"decision": dict(base)}))
    assert ok.changed is False and ok.reason == "version_unchanged"
    for bad in (
        {**base, "changed": "false"},
        {**base, "first_capture": "false"},
        {**base, "previous_version": ["x", SECRET]},
        {**base, "reason": ["r", SECRET]},
        {**base, "reason": "x" * 5000},
        {**base, "extra": SECRET},
        {k: v for k, v in base.items() if k != "reason"},
        {**base, "current_version": "v2"},  # staged mismatch
        {**base, "changed": True, "first_capture": True},
    ):
        with pytest.raises(RuntimeError) as exc:
            detect_change({"version": "v1"}, "v1", "abc",
                          current_available=True,
                          client=Fake({"decision": bad}))
        assert SECRET not in str(exc.value)
    with pytest.raises(RuntimeError):
        detect_change(None, "v1", "abc", current_available=True,
                      client=Fake({"decision": "banana"}))
    with pytest.raises(RuntimeError):
        detect_change(None, "v1", "abc", current_available=True,
                      client=Fake(["x", SECRET]))


def test_capability_refill_judged():
    from src.intel.capabilities import (
        CapabilityRow, build_gap_records, parse_capability_map,
        select_relevant_rows)
    from src.intel.models import Candidate, GapStatus

    row = {"row_id": "r1", "layer": "L", "title": "T", "state": "missing",
           "state_label": "x", "evidence": "e", "file_paths": ["src/a.py"]}
    ok = parse_capability_map("x", client=Fake({"rows": [dict(row)]}))
    assert ok[0].file_paths == ("src/a.py",)
    for bad in (
        {**row, "row_id": ["r", SECRET]},
        {**row, "file_paths": "src/a.py"},
        {**row, "state": "banana"},
        {**row, "extra": SECRET},
        {**row, "title": "x" * 5000},
    ):
        with pytest.raises(RuntimeError) as exc:
            parse_capability_map("x", client=Fake({"rows": [bad]}))
        assert SECRET not in str(exc.value)
    with pytest.raises(RuntimeError):
        parse_capability_map("x", client=Fake({"rows": "banana"}))

    cand = Candidate(repo_url="https://github.com/a/b", name="b",
                     first_seen_at="t", last_assessed_at="t")
    good = [CapabilityRow("r1", "L", "T1", GapStatus.MISSING, "x", "e", ()),
            CapabilityRow("r2", "L", "T2", GapStatus.MISSING, "x", "e", ())]
    assert [r.row_id for r in select_relevant_rows(
        cand, good, client=Fake({"indices": [1]}))] == ["r2"]
    for bad_idx in ([-1], [999], [True], ["0"], [0, 0], "0"):
        with pytest.raises(RuntimeError):
            select_relevant_rows(cand, good, client=Fake({"indices": bad_idx}))

    rec = {"repo_url": "https://github.com/a/b", "capability": "T1",
           "status": "missing", "file_paths": [], "assessed_at": "t",
           "note": "n", "relevant": True}
    gaps = build_gap_records(cand, good, "t",
                             client=Fake({"records": [dict(rec), dict(rec)]}))
    assert len(gaps) == 2 and gaps[0].relevant is True
    for bad in (
        {**rec, "relevant": "false"},
        {**rec, "repo_url": "https://github.com/evil/x"},
        {**rec, "capability": ["c", SECRET]},
        {**rec, "file_paths": "src/a.py"},
        {**rec, "status": "banana"},
        {**rec, "assessed_at": "other"},
        {**rec, "extra": SECRET},
    ):
        with pytest.raises(RuntimeError) as exc:
            build_gap_records(cand, good, "t",
                              client=Fake({"records": [bad, dict(rec)]}))
        assert SECRET not in str(exc.value)
    with pytest.raises(RuntimeError):  # count must match rows
        build_gap_records(cand, good, "t", client=Fake({"records": [dict(rec)]}))


def test_scheduling_verdict_refill_judged(monkeypatch):
    import src.intel.scheduling as sch

    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    monkeypatch.setattr(sch, "_weekly_judge", lambda m, p: {"days": 7})
    assert (sch.next_weekly_run(now) - now).days == 7
    for bad in ({"days": 99999}, {"days": "7"}, {"days": True},
                {"days": 7, "extra": SECRET}, {"action": "x"}):
        monkeypatch.setattr(sch, "_weekly_judge", lambda m, p, b=bad: b)
        with pytest.raises(RuntimeError) as exc:
            sch.next_weekly_run(now)
        assert SECRET not in str(exc.value)

    monkeypatch.setattr(sch, "_weekly_judge",
                        lambda m, p: {"job_key": "jarvis.intel.weekly_scan:2026-W01"})
    assert sch.weekly_job_key(now).endswith("2026-W01")
    for bad in ({"job_key": ["k", SECRET]}, {"job_key": "../../evil"},
                {"job_key": "x" * 500}):
        monkeypatch.setattr(sch, "_weekly_judge", lambda m, p, b=bad: b)
        with pytest.raises(RuntimeError):
            sch.weekly_job_key(now)

    monkeypatch.delenv("JARVIS_INTEL_ALLOW_NETWORK", raising=False)
    monkeypatch.setattr(sch, "_weekly_judge",
                        lambda m, p: {"action": "env", "allow": True})
    assert sch._allow_network(None) is True
    for bad in ({"action": "env", "allow": "false"},
                {"action": "env", "allow": 1},
                {"action": "banana", "allow": True}):
        monkeypatch.setattr(sch, "_weekly_judge", lambda m, p, b=bad: b)
        with pytest.raises(RuntimeError):
            sch._allow_network(None)

    monkeypatch.setattr(sch, "_weekly_judge",
                        lambda m, p: {"action": "path",
                                      "filename": "osi-weekly-20260101.md"})
    assert sch._report_path("/tmp/reports", "2026-01-01").endswith(
        "osi-weekly-20260101.md")
    for bad in ({"action": "path", "filename": "../../evil.md"},
                {"action": "path", "filename": "/etc/passwd"},
                {"action": "banana"}):
        monkeypatch.setattr(sch, "_weekly_judge", lambda m, p, b=bad: b)
        with pytest.raises(RuntimeError):
            sch._report_path("/tmp/reports", "2026-01-01")

    monkeypatch.setattr(sch, "_weekly_judge", lambda m, p: {"action": "banana"})
    with pytest.raises(RuntimeError):
        sch._resolve_now(None, object())
    monkeypatch.setattr(sch, "_weekly_judge", lambda m, p: {"action": "banana"})
    with pytest.raises(RuntimeError):
        sch.scheduler_now(object())


def test_intel_value_exact_shapes():
    from src.common.intel_value import exact_text, https_url

    assert exact_text("ok", 100) == "ok"
    assert exact_text("a\ud800b", 100) is None
    assert exact_text("a\x7fb", 100) is None
    assert exact_text("a\u202eb", 100) is None
    assert https_url("https://github.com/a/b") == "https://github.com/a/b"
    assert https_url(f"https://user:{SECRET}@example.com/x") is None
    assert https_url(f"https://example.com/x#{SECRET}") is None
