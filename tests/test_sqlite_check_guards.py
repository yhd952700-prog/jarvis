"""Sqlite-check guards (2026-12-27): database continuation residual.

Probes before fix: connect_no_mmap passed **connect_kwargs unjudged
(uri="false" truthy enabled URI ?mode= parsing, garbage
isolation_level/detect_types/factory/cached_statements crashed raw
or coerced); SqliteTxMixin crashed AttributeError on missing _lock
and garbage _connection (rollback masking), nested _tx rolled back
the outer transaction, KeyboardInterrupt left the transaction open;
is_sqlite_file hung opening a FIFO; ensure_column crashed IndexError
on garbage PRAGMA rows and OperationalError on a missing table;
journal_mode crashed raw on garbage conn; path-connect crashed
AttributeError when path was never set.
"""
import os
import sqlite3
import threading

import pytest

from src.common.sqlite_no_mmap import connect_no_mmap, journal_mode
from src.common.sqlite_store import (
    SqlitePathConnectMixin,
    SqliteTxMixin,
    ensure_column,
    is_sqlite_file,
)


def test_connect_kwargs_judged_before_sidecar():
    for kwargs in ({"uri": "false"}, {"uri": 1},
                   {"isolation_level": {"x": 1}},
                   {"isolation_level": "BOGUS"},
                   {"detect_types": "x"}, {"detect_types": True},
                   {"detect_types": 99},
                   {"factory": {"x": 1}},
                   {"cached_statements": -1},
                   {"cached_statements": float("nan")},
                   {"cached_statements": True},
                   {"autocommit": "x"},
                   {"bogus_kwarg": 1}):
        with pytest.raises(ValueError):
            connect_no_mmap(":memory:", **kwargs)


def test_tx_missing_lock_and_garbage_connection():
    class Store(SqliteTxMixin):
        def __init__(self):
            self.c = sqlite3.connect(":memory:")
            self.c.execute("create table t(x)")

        def _connection(self):
            return self.c

    store = Store()  # no _lock set: created like close()
    with store._tx() as conn:
        conn.execute("insert into t values(1)")
    assert store.c.execute("select count(*) from t").fetchone()[0] == 1

    class Garbage(SqliteTxMixin):
        def __init__(self):
            self._lock = threading.RLock()

        def _connection(self):
            return {"x": 1}

    with pytest.raises(ValueError):
        with Garbage()._tx():
            pass

    class BadLock(SqliteTxMixin):
        def __init__(self):
            self._lock = {"x": 1}
            self.c = sqlite3.connect(":memory:")

        def _connection(self):
            return self.c

    with pytest.raises(ValueError):
        with BadLock()._tx():
            pass


def test_tx_nested_refused_outer_survives_and_base_rollback():
    class Store(SqliteTxMixin):
        def __init__(self):
            self._lock = threading.RLock()
            self.c = sqlite3.connect(":memory:")
            self.c.execute("create table t(x)")

        def _connection(self):
            return self.c

    store = Store()
    with store._tx() as conn:
        conn.execute("insert into t values(1)")
        with pytest.raises(ValueError):
            with store._tx():
                conn.execute("insert into t values(2)")
    assert store.c.execute("select count(*) from t").fetchone()[0] == 1
    assert store.c.in_transaction is False

    with pytest.raises(KeyboardInterrupt):
        with store._tx() as conn:
            conn.execute("insert into t values(3)")
            raise KeyboardInterrupt
    assert store.c.in_transaction is False
    assert store.c.execute("select count(*) from t").fetchone()[0] == 1


def test_is_sqlite_file_non_regular_reads_false(tmp_path):
    fifo = tmp_path / "f"
    os.mkfifo(fifo)
    assert is_sqlite_file(fifo) is False  # must not hang
    assert is_sqlite_file(tmp_path) is False
    assert is_sqlite_file(":memory:") is False


def test_ensure_column_missing_table_and_garbage_rows():
    conn = sqlite3.connect(":memory:")
    with pytest.raises(ValueError):
        ensure_column(conn, "nope", "c", "TEXT")

    class FakeConn:
        def execute(self, sql):
            return [("x",), (1, 2, 3), "garbage", None]

    with pytest.raises(ValueError):
        ensure_column(FakeConn(), "t", "c", "TEXT")


def test_journal_mode_and_path_connect_garbage():
    for garbage in ({"x": 1}, None, "conn", 123):
        with pytest.raises(ValueError):
            journal_mode(garbage)

    class PathStore(SqlitePathConnectMixin):
        pass

    with pytest.raises(ValueError):
        PathStore()._connect()  # path never set
