"""Route J remaining: queue backpressure + checkpoint crash consistency.

Real runs only: bounded queue must reject loudly (never silently drop
or grow unbounded); a hard-killed writer must leave a readable,
consistent checkpoint DB (WAL recovery), never a torn state.
"""
from __future__ import annotations

import queue
import sqlite3
import subprocess
import sys
import textwrap

import pytest


def test_bounded_queue_backpressure_rejects_loudly():
    q: queue.Queue = queue.Queue(maxsize=3)
    for i in range(3):
        q.put_nowait(i)
    with pytest.raises(queue.Full):
        q.put_nowait(99)
    assert q.qsize() == 3
    assert [q.get_nowait() for _ in range(3)] == [0, 1, 2]


def test_checkpoint_db_survives_hard_kill(tmp_path):
    db = tmp_path / "ckpt.db"
    writer = textwrap.dedent(f"""
        import sqlite3, time
        c = sqlite3.connect({str(db)!r})
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("CREATE TABLE IF NOT EXISTS ckpt "
                  "(id INTEGER PRIMARY KEY, state TEXT)")
        for i in range(50):
            c.execute("INSERT OR REPLACE INTO ckpt VALUES (?,?)",
                      (i, "done" if i < 25 else "pending"))
            c.commit()
        print("ready", flush=True)
        time.sleep(60)
    """)
    proc = subprocess.Popen([sys.executable, "-c", writer],
                            stdout=subprocess.PIPE, text=True)
    try:
        assert proc.stdout.readline().strip() == "ready"
    finally:
        proc.kill()  # SIGKILL: no cleanup, like host death
        proc.wait(timeout=10)
    conn = sqlite3.connect(str(db))
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        rows = conn.execute(
            "SELECT state, COUNT(*) FROM ckpt GROUP BY state").fetchall()
        assert dict(rows) == {"done": 25, "pending": 25}
    finally:
        conn.close()
