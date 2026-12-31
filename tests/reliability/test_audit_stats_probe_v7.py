"""J v7: audit degraded-probe latency root-cause regression.

get_stats() GROUP BY (event_type, outcome) had no covering index, so
every /v1/ready probe full-scanned audit_events incl. details payload
(~3.6s on a large chain), plus a second COUNT(*) scan. Fix: covering
index idx_event_type_outcome + total derived from the breakdown.
"""
from __future__ import annotations

import sqlite3
import time

from src.kernels.audit import AuditEventType, AuditScope, AuditStore


def _seeded_store(tmp_path, n=60_000):
    path = str(tmp_path / "a.db")
    st = AuditStore(path)
    st.log_event(event_type=AuditEventType.KERNEL_IMPLEMENTATION,
                 principal_id="p", scope=AuditScope.L0, outcome="allow",
                 details={"pad": "x" * 500}, correlation_id="c0")
    conn = sqlite3.connect(path)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(audit_events)")]
    row = list(conn.execute("SELECT * FROM audit_events").fetchone())
    idx = {c: i for i, c in enumerate(cols)}
    rows = []
    for i in range(2, n + 1):
        r = list(row)
        r[idx["seq"]] = i
        r[idx["event_id"]] = f"e{i}"
        r[idx["correlation_id"]] = f"c{i}"
        rows.append(tuple(r))
    conn.executemany(
        f"INSERT INTO audit_events VALUES ({','.join('?' * len(cols))})", rows)
    conn.execute("UPDATE chain_state SET last_seq=? WHERE id=1", (n,))
    conn.commit()
    return st, conn


def test_stats_groupby_uses_covering_index(tmp_path):
    _st, conn = _seeded_store(tmp_path, n=100)
    plan = " ".join(str(r) for r in conn.execute(
        "EXPLAIN QUERY PLAN SELECT event_type, outcome, COUNT(*) "
        "FROM audit_events GROUP BY event_type, outcome"))
    assert "idx_event_type_outcome" in plan, plan
    assert "COVERING INDEX" in plan, plan
    conn.close()


def test_get_stats_fast_and_total_matches_breakdown(tmp_path):
    st, conn = _seeded_store(tmp_path)
    conn.close()
    t0 = time.time()
    stats = st.get_stats()
    elapsed = time.time() - t0
    assert stats["total_events"] == 60_000
    assert sum(stats["breakdown"].values()) == stats["total_events"]
    # Pre-fix full scan measured ~0.3s/300k rows warm, seconds cold;
    # index-only must stay well under the degraded-probe budget.
    assert elapsed < 1.0, f"get_stats took {elapsed:.2f}s"
