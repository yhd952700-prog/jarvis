"""Usage-ledger check 2026-12-26.

Finance/expense/upgrade/selfmod ledgers were ledger-check(-b);
their residual named the usage ledger.  Probes before the fix:
bare-string ``owners="alice"`` iterated per character (alice's
rows vanished, account "a" matched); bool/fractional/huge token
counts and list model/session/key/space were str()-ified or
crashed sqlite; cache tokens could exceed total input; a stored
text/blob token row crashed summary/events; garbage days/limit
crashed key/legacy faces; claim accepted a list space as repr;
the meter str()-ified model/label and let cache read+write
exceed input; CostTracker accepted string categories/inf
timestamps/list metadata, updating a budget reset its spend
(budget bypass), and CSV export carried formula cells.
"""
from __future__ import annotations

import sqlite3

import pytest

from src.gateway import account_usage as au


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB",
                       str(tmp_path / "usage.sqlite3"))
    au._initialised.clear()
    yield
    au._initialised.clear()


def _record(**kw):
    base = dict(actor="alice", key_owner="alice", model="m1",
                tokens_in=100, tokens_out=10, correlation_id="c1")
    base.update(kw)
    return au.record_usage(**base)


def test_record_shape_rejected_not_strified(usage_db):
    for kw in (
        dict(tokens_in=True), dict(tokens_out=1.9),
        dict(tokens_in=10 ** 30), dict(tokens_in=-1),
        dict(model=["m"]), dict(model="m" * 100000),
        dict(session_id=["s"]), dict(correlation_id="c\nfake"),
        dict(key_id=["k"]), dict(space_id=["sp"]),
        dict(route_grade="x" * 100000), dict(estimated="false"),
        dict(key_owner=["bob"]),
    ):
        assert _record(**kw) is False, kw
    assert au.usage_summary("alice", include_callers=True)["calls"] == 0
    assert _record() is True


def test_cache_never_exceeds_total_input(usage_db):
    assert _record(tokens_in=100, tokens_cache_read=80,
                   tokens_cache_write=80) is True
    summary = au.usage_summary("alice", include_callers=True)
    assert summary["tokens_cache_read"] == 80
    assert summary["tokens_cache_write"] == 20


def test_bare_string_owners_is_one_account(usage_db):
    assert _record() is True
    assert _record(actor="a", key_owner="a",
                   correlation_id="c2") is True
    summary = au.usage_summary("alice", include_callers=True,
                               owners="alice")
    assert summary["calls"] == 1
    assert [b["key_owner"] for b in summary["by_key_owner"]] == ["alice"]
    events = au.usage_events("alice", include_callers=True,
                             owners="alice")
    assert events["total"] == 1
    # Unrecognised container matches nothing, never unfiltered.
    assert au.usage_summary(
        "alice", include_callers=True, owners=123)["calls"] == 0


def test_bare_string_visible_spaces_is_one_space(usage_db):
    assert _record(space_id="space1") is True
    assert _record(correlation_id="c2", space_id="s") is True
    summary = au.usage_summary("alice", include_callers=True,
                               visible_space_ids="space1")
    assert summary["calls"] == 1
    assert [b["space_id"] for b in summary["by_space"]] == ["space1"]


def test_stored_bad_rows_do_not_crash_or_poison(usage_db):
    assert _record() is True
    conn = sqlite3.connect(au.db_path())
    conn.execute(
        "INSERT INTO account_usage_events(created_at,actor,key_owner,"
        "model,tokens_in,tokens_out,estimated,session_id,"
        "correlation_id,space_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (b"2026-01-01", b"alice", "alice", b"m", "abc", b"\x00\xff",
         "false", b"s", "bad1", ""))
    conn.execute(
        "INSERT INTO account_usage_events(created_at,actor,key_owner,"
        "model,tokens_in,tokens_out,estimated,session_id,"
        "correlation_id,space_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("2026-01-02", "alice", "alice", "m", -500, 10 ** 18,
         1, "s", "bad2", ""))
    conn.commit()
    conn.close()
    summary = au.usage_summary("alice", include_callers=True)
    # Good row 100 in; bad rows contribute 0 / clamped, never
    # negative subtraction or a crash.
    assert summary["tokens_in"] == 100
    assert summary["tokens_out"] <= 10 + 10 ** 12
    events = au.usage_events("alice", include_callers=True)
    bad = [e for e in events["events"]
           if e["correlation_id"] in ("bad1", "bad2")]
    assert len(bad) == 2
    assert all(isinstance(e["model"], str) for e in bad)
    assert [e for e in bad
            if e["correlation_id"] == "bad1"][0]["estimated"] is False


def test_read_faces_garbage_bounds(usage_db):
    assert _record(key_id="key1") is True
    assert au.usage_events("alice", limit=True)["limit"] == 50
    assert au.usage_events("alice", limit="x", offset=-5)["offset"] == 0
    with pytest.raises(ValueError):
        au.usage_events("alice", since="2026-12-02",
                        until="2026-12-01")
    with pytest.raises(ValueError):
        au.key_usage_summary("key1", days="x")
    with pytest.raises(ValueError):
        au.key_usage_summary("key1", days=-1)
    assert au.key_usage_summary("key1", days=10 ** 9)["calls"] == 1
    assert au.list_legacy_usage(limit="x")["count"] == 1
    with pytest.raises(ValueError):
        au.claim_legacy_usage(["sp"], actor="alice")
    with pytest.raises(ValueError):
        au.claim_legacy_usage("space1", actor=["alice"])


def test_meter_shape_and_cache_invariant():
    from src.ai.usage_meter import UsageMeter

    meter = UsageMeter()
    meter.add(["model"], 100, 10, label=["lab"],
              cache_read=80, cache_write=80)
    meter.note_reasoning("x" * 100000)
    snap = meter.snapshot()
    assert snap["model"] == ""
    assert list(snap["by_label"]) == ["__planning__"]
    assert snap["tokens_cache_read"] == 80
    assert snap["tokens_cache_write"] == 20
    assert snap["reasoning"] == ""


def test_cost_tracker_shape_and_budget_update():
    from src.cost.cost_tracker import (CostCategory, CostRecord,
                                       CostTracker)

    tracker = CostTracker()
    record = tracker.record_cost("api_calls", 10, "openai")
    assert record.category is CostCategory.API_CALLS
    assert record.to_dict()["category"] == "api_calls"
    with pytest.raises(ValueError):
        tracker.record_cost(CostCategory.API_CALLS, 1, ["p"])
    with pytest.raises(ValueError):
        tracker.record_cost(CostCategory.API_CALLS, 1, "p",
                            timestamp=float("inf"))
    with pytest.raises(ValueError):
        tracker.record_cost(CostCategory.API_CALLS, 1, "p",
                            metadata=["x"])
    with pytest.raises(ValueError):
        CostRecord(CostCategory.API_CALLS, 1e308, "p")
    tracker.set_budget("b", 100)
    tracker.record_cost(CostCategory.API_CALLS, 90, "p")
    updated = tracker.set_budget("b", 200)
    assert updated.current_spend == 90
    assert tracker.recent_alerts(limit=-1) == tracker.recent_alerts(
        limit=10)[:len(tracker.recent_alerts(limit=-1))]
    csv_text = CostTracker(records=[CostRecord(
        CostCategory.API_CALLS, 1, "=2+5",
        description="@SUM(1)")]).to_csv()
    assert "'=2+5" in csv_text
    assert "'@SUM(1)" in csv_text
