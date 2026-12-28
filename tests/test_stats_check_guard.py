"""stats-check 20261227 guard: dashboard audit-stats presentation shapes."""
import sqlite3

import src.kernels.audit as ka
from src.gateway import dashboard as d

SECRET = "sk-live-" + "A" * 24


def _run(monkeypatch, stats, principals=None):
    monkeypatch.setattr(ka, "audit_stats", lambda: stats)
    return d._scoped_audit_stats(principals)


def test_paths_and_secret_shapes_never_ride(monkeypatch):
    out = _run(monkeypatch, {
        "total_events": 5, "breakdown": {"login:ok": 5},
        "db_path": "/x/db.sqlite",
        "failure_alerts_file": "/home/u/alerts.jsonl",
        "quarantine_dir": "/home/u/q",
        "segment": {"api_key": SECRET},
        "unavailable_reason": SECRET, "writer_id": SECRET,
        "retention_anchor": {"api_key": SECRET},
        "backup": {"last_error": SECRET},
        "failures": 2, "evidence_status": "available",
    })
    for key in ("db_path", "failure_alerts_file", "quarantine_dir",
                "segment", "unavailable_reason", "writer_id",
                "retention_anchor", "backup"):
        assert key not in out
    assert SECRET not in repr(out)
    assert out["total_events"] == 5 and out["failures"] == 2
    assert out["evidence_status"] == "available"


def test_garbage_counts_never_crash_or_fake(monkeypatch):
    for stats in (
        {"total_events": {"api_key": SECRET}, "breakdown": {}},
        {"total_events": -50, "breakdown": {"state_change:x": 999}},
        {"total_events": True, "breakdown": {}},
        {"total_events": "false", "breakdown": {}},
        {"total_events": 3, "breakdown": "state_change:ok"},
        {"total_events": 3, "breakdown": {123: 2}},
        {"total_events": 3, "breakdown": {"state_change:x": {"k": 1}}},
        "garbage", None, [1, 2],
    ):
        out = _run(monkeypatch, stats)
        assert out["total_events"] >= 0
        assert 0 <= out["noise_events"] <= out["total_events"]
        assert out["business_events"] == out["total_events"] - out["noise_events"]
        assert SECRET not in repr(out)


def test_breakdown_secret_key_and_negative_count_dropped(monkeypatch):
    out = _run(monkeypatch, {"total_events": 3, "breakdown": {
        SECRET + ":ok": 3, "state_change:x": -10, "login:ok": 3}})
    assert SECRET not in repr(out)
    assert out["noise_events"] == 0
    assert out["breakdown"] == {"login:ok": 3}


class _FakeStore:
    def _read_only(self, fn):
        conn = sqlite3.connect(":memory:")
        conn.execute(
            "CREATE TABLE audit_events"
            "(event_type TEXT, outcome TEXT, principal_id TEXT)")
        conn.executemany(
            "INSERT INTO audit_events VALUES(?,?,?)",
            [("login", "ok", "a"), ("login", "ok", "alice"),
             ("state_change", "x", "l"), (SECRET, "ok", "alice")])
        return fn(conn)


def test_bare_string_principal_is_one_not_chars(monkeypatch):
    monkeypatch.setattr(ka, "get_audit_store", lambda: _FakeStore())
    out = _run(monkeypatch, {"total_events": 4, "breakdown": {}},
               principals="alice")
    assert out["scope_principals"] == ["alice"]
    assert out["visible_events"] == 2  # alice rows only, never a/l chars
    assert SECRET not in repr(out["breakdown"])


def test_container_principal_dropped_not_crash(monkeypatch):
    monkeypatch.setattr(ka, "get_audit_store", lambda: _FakeStore())
    out = _run(monkeypatch, {"total_events": 4, "breakdown": {}},
               principals=[{"api_key": SECRET}, "alice", "alice"])
    assert out["scope_principals"] == ["alice"]
    assert SECRET not in repr(out)
