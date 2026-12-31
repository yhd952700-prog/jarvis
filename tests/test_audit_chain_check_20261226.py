"""Audit-chain residual guard (2026-12-26).

Probes: hashutil canonical_json emitted illegal JSON for NaN/Infinity
and coerced int keys into string-key collisions; event_payload
crashed AttributeError on garbage; state_change details could forge
the reserved action and garbage action repr leaked into the warning
log; durability vacuum_into created a missing source and fake
snapshot, interpolated busy_timeout into PRAGMA, and echoed container
level repr.
"""
import logging
import sqlite3

import pytest

from src.kernels.audit.durability import (
    configure_audit_durability, snapshot_audit_db, vacuum_into)
from src.kernels.audit.hashutil import canonical_json, event_payload
from src.kernels.audit.state_change import make_state_auditor


def test_canonical_json_refuses_illegal_shapes():
    assert canonical_json({"b": 1, "a": [True, None]}) == '{"a":[true,null],"b":1}'
    for bad in ({"x": float("nan")}, {"x": float("inf")},
                {"x": {"y": float("-inf")}}, {1: "a"}, {"1": "a", 1: "b"},
                [1, 2], "x", None, {"x": object()}, {"x": {1: "a"}}):
        with pytest.raises(ValueError):
            canonical_json(bad)


def test_event_payload_judges_garbage():
    class Ev:
        event_id = "e1"; event_type = "state_change"
        principal_id = "alice"; scope = "L1"; timestamp = 1.5
        correlation_id = None; outcome = "allow"; details = {"k": 1}
    payload = event_payload(Ev())
    assert payload["event_type"] == "state_change"
    assert payload["correlation_id"] is None
    for mutate in (
            lambda e: setattr(e, "event_type", {"token": "s"}),
            lambda e: setattr(e, "principal_id", {"token": "s"}),
            lambda e: setattr(e, "timestamp", float("nan")),
            lambda e: setattr(e, "details", {"x": float("inf")}),
            lambda e: setattr(e, "details", ["x"]),
            lambda e: setattr(e, "outcome", "a b\nc")):
        ev = Ev(); mutate(ev)
        with pytest.raises(ValueError):
            event_payload(ev)
    with pytest.raises(ValueError):
        event_payload(object())


def test_state_auditor_action_cannot_be_forged(monkeypatch, caplog):
    import src.kernels.audit as audit_mod
    seen = []
    monkeypatch.setattr(audit_mod, "log_event",
                        lambda *a, **k: seen.append((a, k)))
    aud = make_state_auditor(logging.getLogger("t-chain"), "t")
    aud("real.action", principal_id="", outcome="success",
        details={"action": "forged", "x": 1}, correlation_id="c1")
    assert seen[0][0][4] == {"action": "real.action", "x": 1}
    assert seen[0][0][1] == "system"
    seen.clear()
    with caplog.at_level(logging.WARNING):
        aud({"token": "secret"}, principal_id={"token": "s"},
            outcome=["ok"], details="nope", correlation_id=None)
    assert seen == []
    assert "secret" not in caplog.text


def _make_db(path):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE audit_events (x INTEGER)")
    conn.execute("INSERT INTO audit_events VALUES (1)")
    conn.commit(); conn.close()


def test_vacuum_refuses_missing_source_and_garbage_timeout(tmp_path):
    missing = tmp_path / "missing.db"; dst = tmp_path / "snap.db"
    with pytest.raises((ValueError, FileNotFoundError)):
        vacuum_into(str(missing), str(dst))
    assert not missing.exists() and not dst.exists()
    src = tmp_path / "a.db"; _make_db(str(src))
    for bad in ("5000; PRAGMA user_version=7", float("nan"), -5, True,
                10 ** 30, "abc", 1.5, None):
        out = tmp_path / "s2.db"
        with pytest.raises(ValueError):
            vacuum_into(str(src), str(out), busy_timeout_ms=bad)
        assert not out.exists()
    for bad_src, bad_dst in (({"t": 1}, str(tmp_path / "x.db")),
                             (str(src), {"t": 1}), ("", str(tmp_path / "x.db"))):
        with pytest.raises(ValueError):
            vacuum_into(bad_src, bad_dst)
    ok = tmp_path / "ok.db"
    vacuum_into(str(src), str(ok), busy_timeout_ms=0)
    assert ok.exists()


def test_durability_level_and_snapshot_counts(tmp_path):
    conn = sqlite3.connect(":memory:")
    assert configure_audit_durability(conn, "FULL") == "FULL"
    with pytest.raises(ValueError) as exc:
        configure_audit_durability(conn, {"token": "secret"})
    assert "secret" not in str(exc.value)
    src = tmp_path / "a.db"; _make_db(str(src))
    dst = tmp_path / "snap.db"
    assert snapshot_audit_db(str(src), str(dst)) == (1, 1)
    with pytest.raises((ValueError, FileExistsError)):
        snapshot_audit_db(str(src), str(src))
