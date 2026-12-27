"""Renewal residual guards: legacy memory TTL, checkpoint re-stamp."""
import json
import math
import sqlite3

from src.gateway.account_memory import _legacy_ttl_days, _refresh_expired
from src.kernels.audit.verification import (
    discard_checkpoints_from,
    refresh_checkpoint,
    stale_checkpoints,
)


def _memory_conn(tags="[]"):
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE memory_entries "
        "(key_hash TEXT, expires_at TEXT, tags TEXT)")
    conn.execute(
        "INSERT INTO memory_entries VALUES "
        "('k1', '2020-01-01T00:00:00+00:00', ?)", (tags,))
    return conn


def test_legacy_ttl_env_huge_or_garbage_never_crashes_renewal(monkeypatch):
    for raw, want in [("999999999999", 3650), ("x", 30), ("", 30),
                      ("-5", 1), ("0", 1), ("45", 45)]:
        monkeypatch.setenv("JARVIS_LEGACY_MEMORY_TTL_DAYS", raw)
        assert _legacy_ttl_days() == want
    monkeypatch.setenv("JARVIS_LEGACY_MEMORY_TTL_DAYS", "999999999999")
    conn = _memory_conn()
    assert _refresh_expired(conn, _legacy_ttl_days()) == 1


def test_refresh_expired_garbage_ttl_refuses_no_fake_renewal():
    for ttl in [True, 1.5, "30", -5, 0, None, [30], math.nan,
                math.inf, 10 ** 12]:
        conn = _memory_conn()
        assert _refresh_expired(conn, ttl) == 0
        row = conn.execute(
            "SELECT expires_at, tags FROM memory_entries").fetchone()
        assert row == ("2020-01-01T00:00:00+00:00", "[]")
    conn = _memory_conn()
    assert _refresh_expired(conn, 30) == 1
    expires = conn.execute(
        "SELECT expires_at FROM memory_entries").fetchone()[0]
    assert expires > "2020-01-01T00:00:00+00:00"


def test_refresh_expired_cleans_garbage_tags():
    conn = _memory_conn(json.dumps(
        [{"secret": "x"}, 123, None, "ok", "x" * 5000]))
    assert _refresh_expired(conn, 30) == 1
    tags = json.loads(conn.execute(
        "SELECT tags FROM memory_entries").fetchone()[0])
    assert "ok" in tags
    assert "legacy-ttl-refreshed" in tags
    assert all(isinstance(t, str) and len(t) <= 256 for t in tags)
    assert not any("secret" in t for t in tags)


def _checkpoint_conn():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE verification_checkpoints (id INTEGER, "
        "start_seq INT, end_seq INT, start_link_hash TEXT, "
        "end_link_hash TEXT, end_event_hash TEXT, event_count INT, "
        "verified_at REAL, method TEXT)")
    conn.execute(
        "INSERT INTO verification_checkpoints VALUES "
        "(1, 1, 10, 'a', 'h', 'e', 10, 0, 'm')")
    return conn


def test_refresh_checkpoint_garbage_identity_never_stamps():
    for args in [(True, "h", 10), (1.0, "h", 10), ("1", "h", 10),
                 (1, ["h"], 10), (1, "", 10), (1, "h", True),
                 (1, "h", 10.0), (None, "h", 10), ([1], "h", 10),
                 (1, "h", -1), (0, "h", 10)]:
        conn = _checkpoint_conn()
        assert refresh_checkpoint(conn, *args) is False
        assert conn.execute(
            "SELECT verified_at FROM verification_checkpoints"
        ).fetchone()[0] == 0
    conn = _checkpoint_conn()
    assert refresh_checkpoint(conn, 1, "h", 10) is True
    assert conn.execute(
        "SELECT verified_at FROM verification_checkpoints"
    ).fetchone()[0] > 0


def test_discard_checkpoints_garbage_seq_deletes_nothing():
    for seq in [True, "5", 5.5, None, [5], -1, math.nan]:
        conn = _checkpoint_conn()
        assert discard_checkpoints_from(conn, seq) == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM verification_checkpoints"
        ).fetchone()[0] == 1
    conn = _checkpoint_conn()
    assert discard_checkpoints_from(conn, 5) == 1


def test_stale_checkpoints_garbage_window_never_fake_fresh():
    conn = _checkpoint_conn()
    # Garbage max_age must not crash nor read as "nothing stale".
    for kw in [dict(max_age_sec="x"), dict(max_age_sec=math.nan),
               dict(max_age_sec=math.inf), dict(max_age_sec=-1),
               dict(max_age_sec=True), dict(limit="2"),
               dict(limit=[2]), dict(limit=True), dict(limit=-1)]:
        rows = stale_checkpoints(conn, **kw)
        assert isinstance(rows, list)
    assert len(stale_checkpoints(conn, max_age_sec=math.nan)) == 1
    assert len(stale_checkpoints(conn, limit=-1)) == 1
    assert stale_checkpoints(conn, floor_seq=[5]) != []
    assert len(stale_checkpoints(conn, limit=1)) == 1
