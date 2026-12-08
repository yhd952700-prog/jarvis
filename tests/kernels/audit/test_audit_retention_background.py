"""Audit retention runs off the event loop (P2).

The retention scan used to run synchronously inside ``AuditStore.log_event``
-- which the heartbeat (``local_heartbeat``) and gateway handlers call on the
event-loop thread -- stalling the loop for 15-47s on a ~90MB audit DB
(soak §28). ``_maybe_prune`` now only does the cheap throttle check on the
caller's thread and schedules the pass on a single-worker background thread.

These tests cover the three required states:
1. retention semantics are unchanged (expired rows deleted, live rows kept);
2. the event loop is not blocked while a pass is due/running;
3. the pass actually runs on the background thread, and concurrent triggers
   do not pile up passes.
"""

from __future__ import annotations

import asyncio
import threading
import time

from src.kernels.audit import AuditEventType, AuditScope, AuditStore


def _store(tmp_path, monkeypatch, **env):
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_ENABLED", "1")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_DAYS", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_ROWS", "50")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_BYTES", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MIN_KEEP", "10")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_DELETE", "50")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_INTERVAL_SEC", "1")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return AuditStore(str(tmp_path / "audit.db"))


def _log(store: AuditStore, count: int, start: int = 0) -> None:
    for i in range(start, start + count):
        store.log_event(
            AuditEventType.POLICY_EVAL, "user-1", AuditScope.L0, "allow",
            {"i": i},
        )


def _rows(store: AuditStore):
    return store._conn.execute(
        "SELECT COUNT(*), MIN(seq), MAX(seq) FROM audit_events").fetchone()


def test_background_prune_deletes_only_expired_rows(tmp_path, monkeypatch):
    """Age window: rows older than the window are pruned, live rows kept.

    The old rows are logged under a faked wall clock so their stored
    timestamps -- and therefore their chain hashes, which commit to the
    timestamp -- are genuinely old. (Rewriting timestamps with raw SQL
    afterwards would forge the chain and ``verify_integrity`` would
    rightfully fail; that is tamper detection, not a retention bug.)
    Retention is switched off while the fixture is built so no background
    pass can prune mid-build, then switched back on for the pass under test.
    """
    store = _store(
        tmp_path, monkeypatch,
        JARVIS_AUDIT_RETENTION_DAYS="30",
        JARVIS_AUDIT_RETENTION_MAX_ROWS="0",  # row ceiling off: age decides
        JARVIS_AUDIT_RETENTION_MIN_KEEP="10",
    )
    store._retention["enabled"] = False
    old_ts = time.time() - 40 * 86400
    real_time = time.time
    try:
        time.time = lambda: old_ts
        _log(store, 20)
    finally:
        time.time = real_time
    _log(store, 20, start=20)
    assert store.wait_for_background_prune(timeout=30.0)

    store._retention["enabled"] = True
    store._retention_last_check = 0.0
    store._maybe_prune()
    assert store.wait_for_background_prune(timeout=30.0)

    floor, _, _ = store._retention_state(store._conn)
    assert floor == 20
    count, low, high = _rows(store)
    assert count == 20
    assert low == 21
    assert high == 40
    ok, checked = store.verify_integrity()
    assert ok is True
    assert checked == 20


def test_prune_runs_off_event_loop(tmp_path, monkeypatch):
    """A due retention pass must not stall the calling (event-loop) thread."""
    store = _store(tmp_path, monkeypatch)
    _log(store, 150)
    assert store.wait_for_background_prune(timeout=30.0)

    gaps: list[float] = []
    elapsed = {"log_event": None}

    async def _main() -> None:
        stop = False

        async def ticker() -> None:
            last = time.monotonic()
            while not stop:
                await asyncio.sleep(0.01)
                tick = time.monotonic()
                gaps.append(tick - last)
                last = tick

        task = asyncio.create_task(ticker())
        # Force the throttle to expire so this append schedules a real pass:
        # 150 rows vs a 50-row ceiling means a prune is due.
        store._retention_last_check = 0.0
        start = time.monotonic()
        store.log_event(
            AuditEventType.POLICY_EVAL, "user-1", AuditScope.L0, "allow",
            {"i": 150},
        )
        elapsed["log_event"] = time.monotonic() - start
        # Let the ticker sample the loop while the background pass runs.
        await asyncio.sleep(0.5)
        stop = True
        await task

    asyncio.run(_main())

    # The append (throttle check + schedule) returns immediately; the loop
    # keeps ticking at ~10ms while the scan/prune runs in the background.
    assert elapsed["log_event"] is not None and elapsed["log_event"] < 1.0
    assert gaps, "ticker never ran"
    assert max(gaps) < 1.0, f"event loop stalled for {max(gaps):.3f}s"

    assert store.wait_for_background_prune(timeout=30.0)
    floor, _, _ = store._retention_state(store._conn)
    assert floor > 0
    ok, _ = store.verify_integrity()
    assert ok is True


def test_retention_age_query_uses_timestamp_index(tmp_path, monkeypatch):
    """Pin the fast plan for the age cutoff query (soak §28 root cause).

    Without ``INDEXED BY idx_timestamp`` the planner walks ``uidx_seq``
    backwards and probes the table for every row's timestamp: on a ~105MB
    DB with zero expired rows that measured 183s cold-cache -- the stall
    itself. The hinted plan scans only rows with timestamp < cutoff
    (0.01s, identical result).
    """
    store = _store(tmp_path, monkeypatch, JARVIS_AUDIT_RETENTION_DAYS="30")
    _log(store, 5)
    assert store.wait_for_background_prune(timeout=30.0)
    plan = store._conn.execute(
        "EXPLAIN QUERY PLAN SELECT MAX(seq) FROM audit_events "
        "INDEXED BY idx_timestamp WHERE timestamp < ?",
        (time.time(),)).fetchall()
    assert any("idx_timestamp" in str(row) for row in plan)
    # And the real code path agrees: nothing expired, nothing due.
    cut, floor, tail = store._read_only(store._retention_plan)
    assert cut == floor == 0
    assert tail == 5


def test_prune_survives_shared_connection_closed_mid_pass(tmp_path, monkeypatch):
    """Closing ``store._conn`` while a pass runs must not crash the process.

    Regression: the first background implementation ran the pass on the
    shared connection, and a caller closing it mid-pass segfaulted inside
    the sqlite3 C layer (``test_audit_fork_detection``). The worker now
    owns a short-lived connection per pass, so the close is harmless and
    the pass still completes on the file. This test would kill the whole
    pytest process if the bug came back -- passing IS the assertion.
    """
    import sqlite3

    store = _store(tmp_path, monkeypatch)
    # Build with retention off so no pass can prune mid-build (the pass
    # scheduled by the first append would otherwise race the logging and
    # make the expected floor/count timing-dependent).
    store._retention["enabled"] = False
    _log(store, 150)
    assert store.wait_for_background_prune(timeout=30.0)
    store._retention["enabled"] = True
    store._retention_last_check = 0.0
    store._maybe_prune()
    # Close the shared connection immediately, without waiting: the pass
    # must finish on its own connection regardless.
    store._conn.close()
    assert store.wait_for_background_prune(timeout=30.0)

    db_path = str(tmp_path / "audit.db")
    raw = sqlite3.connect(db_path)
    try:
        floor = raw.execute(
            "SELECT pruned_through_seq FROM retention_state WHERE id = 1"
        ).fetchone()[0]
        count = raw.execute(
            "SELECT COUNT(*) FROM audit_events").fetchone()[0]
    finally:
        raw.close()
    assert floor > 0
    assert count == 100  # 150 logged - 50 pruned in the one bounded pass


def test_prune_runs_on_background_thread(tmp_path, monkeypatch):
    """The retention pass executes on the audit-retention worker thread."""
    store = _store(tmp_path, monkeypatch)
    _log(store, 150)
    assert store.wait_for_background_prune(timeout=30.0)

    seen: list[str] = []
    original = store._prune_now

    def spy(conn=None) -> None:
        seen.append(threading.current_thread().name)
        return original(conn)

    store._prune_now = spy  # type: ignore[method-assign]
    try:
        store._retention_last_check = 0.0
        store._maybe_prune()
        assert store.wait_for_background_prune(timeout=30.0)
    finally:
        store._prune_now = original  # type: ignore[method-assign]

    assert seen, "background pass never ran"
    assert all(name.startswith("audit-retention") for name in seen)
    assert all(name != threading.current_thread().name for name in seen)
    floor, _, _ = store._retention_state(store._conn)
    assert floor > 0


def test_prune_scheduling_dedupes_while_pass_running(tmp_path, monkeypatch):
    """Rapid re-triggers while a pass runs queue no second pass."""
    store = _store(tmp_path, monkeypatch)
    _log(store, 150)
    assert store.wait_for_background_prune(timeout=30.0)

    entered = threading.Event()
    release = threading.Event()
    original = store._prune_now

    def blocking_spy(conn=None) -> None:
        entered.set()
        assert release.wait(timeout=30.0), "test released the pass too late"
        return original(conn)

    store._prune_now = blocking_spy  # type: ignore[method-assign]
    try:
        store._retention_last_check = 0.0
        store._maybe_prune()
        assert entered.wait(timeout=30.0), "background pass never started"
        first_future = store._prune_future
        assert first_future is not None

        # Second and third triggers while the first pass is still running.
        store._retention_last_check = 0.0
        store._maybe_prune()
        store._retention_last_check = 0.0
        store._maybe_prune()
        assert store._prune_future is first_future
    finally:
        release.set()
        store.wait_for_background_prune(timeout=30.0)
        store._prune_now = original  # type: ignore[method-assign]

    assert first_future.done()
    floor, _, _ = store._retention_state(store._conn)
    assert floor > 0
