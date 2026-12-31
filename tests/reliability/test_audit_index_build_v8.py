"""J v8: legacy large-DB index-build cost on the upgrade (open) path.

v7 added idx_event_type_outcome to _SCHEMA_STATEMENTS, so the first
AuditStore open of a pre-v7 database builds it inline. Measured locally
2026-12-31 (details payload 500B/row, retention+backup off):
  200k rows / 189MB: upgrade init 1.47-1.55s, manual CREATE INDEX
    2.6-3.2s with a concurrent writer blocked for the whole build,
    second init (IF NOT EXISTS no-op) 0.14s, get_stats 0.024s.
  500k rows / 472MB: upgrade init 11.5s, writer blocked 12.0s,
    get_stats after 0.071s (vs 0.63s GROUP BY without the index).
So the one-time upgrade cost is seconds-to-tens-of-seconds of startup
latency and full writer block on large legacy chains; it is NOT free
and must not silently grow (e.g. a wider index or per-open rebuild).
Deferred/background build (auto_vacuum-migration pattern) is the known
follow-up if 500k+ legacy chains must open without the stall.
"""
from __future__ import annotations

import os
import sqlite3
import time

import pytest

from src.kernels.audit import AuditEventType, AuditScope, AuditStore


@pytest.fixture(autouse=True)
def _no_retention_or_backup(monkeypatch):
    # Retention would prune 5k rows on open and backup would VACUUM the
    # whole file; both would corrupt the build-cost measurement.
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_ENABLED", "0")
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", "0")


def _legacy_db(tmp_path, n=200_000):
    """Seeded DB with the v7 covering index dropped (pre-v7 shape)."""
    path = str(tmp_path / "legacy.db")
    st = AuditStore(path)
    st.log_event(event_type=AuditEventType.KERNEL_IMPLEMENTATION,
                 principal_id="p", scope=AuditScope.L0, outcome="allow",
                 details={"pad": "x" * 500}, correlation_id="c0")
    conn = sqlite3.connect(path)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(audit_events)")]
    row = list(conn.execute("SELECT * FROM audit_events").fetchone())
    idx = {c: i for i, c in enumerate(cols)}
    types = ["kernel_implementation", "tool_call", "approval", "model_call"]
    outs = ["allow", "deny", "error"]
    batch = []
    for i in range(2, n + 1):
        r = list(row)
        r[idx["seq"]] = i
        r[idx["event_id"]] = f"e{i}"
        r[idx["correlation_id"]] = f"c{i}"
        r[idx["event_type"]] = types[i % 4]
        r[idx["outcome"]] = outs[i % 3]
        batch.append(tuple(r))
        if len(batch) == 20_000:
            conn.executemany(
                f"INSERT INTO audit_events VALUES ({','.join('?' * len(cols))})",
                batch)
            batch = []
    if batch:
        conn.executemany(
            f"INSERT INTO audit_events VALUES ({','.join('?' * len(cols))})",
            batch)
    conn.execute("UPDATE chain_state SET last_seq=? WHERE id=1", (n,))
    conn.execute("DROP INDEX idx_event_type_outcome")
    conn.commit()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    return path


def test_upgrade_init_builds_index_within_budget(tmp_path):
    path = _legacy_db(tmp_path)
    assert os.path.getsize(path) > 100_000_000  # really a large legacy DB
    t0 = time.time()
    st = AuditStore(path)  # first open of pre-v7 DB builds the index inline
    build_elapsed = time.time() - t0
    # Measured 1.5s locally; budget leaves CI headroom but catches a
    # per-open rebuild or a much wider index (500k rows measured 11.5s).
    assert build_elapsed < 10.0, f"upgrade init took {build_elapsed:.2f}s"
    # J v9: large-DB build is deferred to a background thread; startup
    # returns first, index lands after the join.
    assert st._wait_stats_index(60.0) == "ready"
    conn = sqlite3.connect(path)
    names = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index'")}
    conn.close()
    assert "idx_event_type_outcome" in names
    stats = st.get_stats()
    assert stats["total_events"] == 200_000
    assert sum(stats["breakdown"].values()) == 200_000


def test_second_init_is_noop_fast(tmp_path):
    path = _legacy_db(tmp_path, n=60_000)
    AuditStore(path)  # upgrade: builds index
    t0 = time.time()
    st = AuditStore(path)  # IF NOT EXISTS: must not rebuild
    elapsed = time.time() - t0
    assert elapsed < 2.0, f"second init took {elapsed:.2f}s (rebuild?)"
    assert st.get_stats()["total_events"] == 60_000
