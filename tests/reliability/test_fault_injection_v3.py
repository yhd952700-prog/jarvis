"""Route I/J next: DB/Redis fault injection + cost-limit hard stop.

Real runs only, fail-closed assertions:
- SQLite under an exclusive lock must fail loudly (bounded), then
  succeed after release -- never silently drop the write.
- A corrupted DB file must raise, never read as empty/fresh.
- Redis coordination with a dead client must raise
  CoordinationUnavailableError on connect and on command -- a lease
  must never be granted while the backend is unreachable.
- Employee budget: reaching the calls limit must hard-stop the next
  dispatch (BudgetExceeded) before any model call; an unreadable
  budget store must fail closed, never wave work through.
Real-model cost accounting stays NOT_VERIFIED (no live model key in
this environment); unpriced usage is asserted cost_complete=False,
never silently counted as $0-complete.
"""
from __future__ import annotations

import sqlite3

import pytest


def test_sqlite_exclusive_lock_fails_loudly_then_recovers(tmp_path):
    db = tmp_path / "locked.db"
    holder = sqlite3.connect(str(db))
    holder.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    holder.execute("BEGIN EXCLUSIVE")
    holder.execute("INSERT INTO t VALUES (1, 'held')")
    writer = sqlite3.connect(str(db), timeout=0.2)
    try:
        with pytest.raises(sqlite3.OperationalError):
            writer.execute("INSERT INTO t VALUES (2, 'blocked')")
            writer.commit()
    finally:
        writer.close()
        holder.commit()
        holder.close()
    # After release the same write lands; nothing was silently lost.
    conn = sqlite3.connect(str(db), timeout=2)
    try:
        conn.execute("INSERT INTO t VALUES (2, 'blocked')")
        conn.commit()
        rows = conn.execute("SELECT id, v FROM t ORDER BY id").fetchall()
        assert rows == [(1, "held"), (2, "blocked")]
    finally:
        conn.close()


def test_corrupt_db_raises_never_reads_as_empty(tmp_path):
    db = tmp_path / "corrupt.db"
    db.write_bytes(b"not-a-sqlite-database" * 64)
    conn = sqlite3.connect(str(db))
    try:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("SELECT name FROM sqlite_master").fetchall()
    finally:
        conn.close()


class _DeadRedisClient:
    """Injected client simulating a Redis that died mid-flight."""

    def ping(self):
        raise ConnectionError("redis gone")

    def eval(self, *args):
        raise ConnectionError("redis gone")

    def get(self, *args):
        raise ConnectionError("redis gone")


def test_redis_dead_backend_fails_closed():
    from src.distribution.coordination import (
        CoordinationUnavailableError,
        RedisLease,
    )

    lease = RedisLease(client=_DeadRedisClient())
    with pytest.raises(CoordinationUnavailableError):
        lease.connect()
    # Even bypassing connect, a command on the dead backend must
    # raise -- never return a granted lease / consumed key.
    lease._connected = True
    with pytest.raises(CoordinationUnavailableError):
        lease.acquire("worker-a")
    from src.distribution.coordination import FencingToken

    with pytest.raises(CoordinationUnavailableError):
        lease.consume("worker-a", FencingToken(1), "corr-1")


def test_budget_calls_limit_hard_stops_next_dispatch(tmp_path, monkeypatch):
    # Workspace root outranks data dir for budget store; CI sets it
    # globally, so isolate or the store lands outside tmp (shard12).
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    from src.ai import budget

    budget.set_employee_budget("alice", {"calls_limit": 2, "period": "day"})
    assert budget.require_employee_budget("alice")["exceeded"] is False
    view = budget.record_goal_usage("alice", {"calls": 1})
    assert view["usage"]["calls"] == 1
    # Unpriced usage must stay honestly incomplete, not $0-complete.
    assert view["usage"]["cost_complete"] is False
    budget.record_goal_usage("alice", {"calls": 1})
    with pytest.raises(budget.BudgetExceeded) as excinfo:
        budget.require_employee_budget("alice")
    assert excinfo.value.violations[0]["kind"] == "calls"
    assert excinfo.value.violations[0]["used"] == 2


def test_budget_store_unreadable_fails_closed(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data))
    from src.ai import budget

    budget.set_employee_budget("bob", {"calls_limit": 5, "period": "day"})
    store_file = data / "jarvis_employee_budgets.json"
    assert store_file.exists()
    store_file.write_text("{corrupt json", encoding="utf-8")
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("bob")
