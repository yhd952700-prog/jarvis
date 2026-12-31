"""Route J fault expansion v6: WAL concurrent writers, breaker close,
disk-full loud error. k6/model NOT_VERIFIED until Actions/live key.
"""
from __future__ import annotations

import os
import sqlite3
import threading

import pytest


def test_wal_concurrent_writers_no_lost_rows(tmp_path):
    db = str(tmp_path / "c.db")
    c = sqlite3.connect(db)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE t (id INTEGER)")
    c.commit(); c.close()
    def writer(base):
        conn = sqlite3.connect(db, timeout=10)
        conn.executemany("INSERT INTO t VALUES (?)",
                         [(base + i,) for i in range(25)])
        conn.commit(); conn.close()
    threads = [threading.Thread(target=writer, args=(n * 100,))
               for n in range(4)]
    [t.start() for t in threads]; [t.join(30) for t in threads]
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 100
    conn.close()


def test_breaker_success_after_reset_closes():
    pytest.importorskip("pybreaker")
    from src.common.circuit_breaking import BreakerCore
    import time
    breaker = BreakerCore(fail_max=1, reset_timeout=0.2, name="v6-close")
    with pytest.raises(ConnectionError):
        breaker.call(lambda: (_ for _ in ()).throw(ConnectionError("x")))
    assert breaker.state == "open"
    time.sleep(0.35)
    assert breaker.call(lambda: "ok") == "ok"
    assert breaker.state == "closed"


def test_disk_full_write_is_loud():
    if not os.path.exists("/dev/full"):
        pytest.skip("/dev/full unavailable")
    with pytest.raises(OSError):
        with open("/dev/full", "wb") as fh:
            fh.write(b"x" * 4096)
            fh.flush()
            os.fsync(fh.fileno())
