"""Route J fault expansion v5: breaker re-open, WAL crash, lock wait.

Real runs. k6 load + real-model behaviour stay NOT_VERIFIED until
GitHub Actions terminal / live model key.
"""
from __future__ import annotations

import sqlite3
import subprocess
import sys
import time

import pytest


def _boom():
    raise ConnectionError("downstream down")


def test_breaker_half_open_failure_reopens():
    from src.common.circuit_breaking import BreakerCore, BreakerUnavailable

    breaker = BreakerCore(fail_max=2, reset_timeout=0.2, name="v5-reopen")
    for _ in range(2):
        with pytest.raises(ConnectionError):
            breaker.call(_boom)
    assert breaker.state == "open"
    time.sleep(0.35)
    with pytest.raises(ConnectionError):
        breaker.call(_boom)  # half-open probe fails -> re-open
    assert breaker.state == "open"
    calls = []
    with pytest.raises(BreakerUnavailable):
        breaker.call(lambda: calls.append(1))
    assert calls == []


def test_wal_survives_hard_kill(tmp_path):
    db = tmp_path / "wal.db"
    code = (
        "import sqlite3,os,signal;"
        f"c=sqlite3.connect({str(db)!r});"
        "c.execute('PRAGMA journal_mode=WAL');"
        "c.execute('CREATE TABLE t (id INTEGER)');"
        "c.executemany('INSERT INTO t VALUES (?)',[(i,) for i in range(50)]);"
        "c.commit();"
        "os.kill(os.getpid(),signal.SIGKILL)"
    )
    proc = subprocess.run([sys.executable, "-c", code], timeout=60)
    assert proc.returncode != 0  # really hard-killed
    conn = sqlite3.connect(str(db))
    try:
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 50
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        conn.close()


def test_locked_db_waits_with_busy_timeout(tmp_path):
    db = tmp_path / "lock.db"
    holder = sqlite3.connect(str(db))
    holder.execute("CREATE TABLE t (id INTEGER)")
    holder.commit()
    holder.execute("BEGIN IMMEDIATE")
    holder.execute("INSERT INTO t VALUES (1)")
    waiter = sqlite3.connect(str(db), timeout=0.3)
    waiter.execute("PRAGMA busy_timeout=300")
    try:
        started = time.perf_counter()
        with pytest.raises(sqlite3.OperationalError):
            waiter.execute("INSERT INTO t VALUES (2)")
        elapsed = time.perf_counter() - started
        assert elapsed < 5.0  # bounded wait, never hangs forever
    finally:
        waiter.close()
        holder.rollback()
        holder.close()
    # After release the write lands for real.
    conn = sqlite3.connect(str(db))
    try:
        conn.execute("INSERT INTO t VALUES (2)")
        conn.commit()
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 1
    finally:
        conn.close()
