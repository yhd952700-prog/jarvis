"""Route J fault expansion v4: circuit breaker + read-only DB.

Real runs, fail-closed:
- Breaker opens after fail_max consecutive failures, then rejects
  fast with BreakerUnavailable without invoking the downstream.
- After reset_timeout the breaker half-opens; a success closes it
  and normal calls resume (recovery is real, not a stuck-open).
- A success in closed state clears the consecutive-failure count,
  so intermittent failures below threshold never trip the breaker.
- SQLite opened read-only must raise on write, never pretend the
  write landed (disk/permission fault surface).
Real-model behaviour remains NOT_VERIFIED (no live model key here).
"""
from __future__ import annotations

import sqlite3
import time

import pytest


def _boom():
    raise ConnectionError("downstream down")


def test_breaker_opens_and_rejects_without_calling_downstream():
    from src.common.circuit_breaking import BreakerCore, BreakerUnavailable

    breaker = BreakerCore(fail_max=3, reset_timeout=30.0, name="v4-open")
    for _ in range(3):
        with pytest.raises(ConnectionError):
            breaker.call(_boom)
    assert breaker.state == "open"
    calls = []
    with pytest.raises(BreakerUnavailable):
        breaker.call(lambda: calls.append(1))
    assert calls == []  # rejected fast, downstream never invoked


def test_breaker_half_open_recovers_on_success():
    from src.common.circuit_breaking import BreakerCore

    breaker = BreakerCore(fail_max=2, reset_timeout=0.2, name="v4-recover")
    for _ in range(2):
        with pytest.raises(ConnectionError):
            breaker.call(_boom)
    assert breaker.state == "open"
    time.sleep(0.35)
    assert breaker.call(lambda: "ok") == "ok"
    assert breaker.state == "closed"
    assert breaker.call(lambda: 42) == 42


def test_intermittent_failures_below_threshold_never_trip():
    from src.common.circuit_breaking import BreakerCore

    breaker = BreakerCore(fail_max=3, reset_timeout=30.0, name="v4-intermit")
    for _ in range(5):
        with pytest.raises(ConnectionError):
            breaker.call(_boom)
        with pytest.raises(ConnectionError):
            breaker.call(_boom)
        assert breaker.call(lambda: "ok") == "ok"  # clears counter
    assert breaker.state == "closed"


def test_readonly_db_write_raises_never_pretends(tmp_path):
    db = tmp_path / "ro.db"
    conn = sqlite3.connect(str(db))
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
    conn.commit()
    conn.close()
    ro = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            ro.execute("INSERT INTO t VALUES (1)")
            ro.commit()
        assert ro.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 0
    finally:
        ro.close()
