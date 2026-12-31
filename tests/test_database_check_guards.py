"""Database-check guards (2026-12-27): residual database shapes.

Probes before fix: is_sqlite_file crashed on container/None and
treated an int as a file descriptor; open_sqlite_schema crashed on
container path/schema and leaked the connection on bad schema;
ensure_column crashed on case-variant duplicate columns, accepted
empty DDL and garbage identifiers; close crashed on garbage _conn /
missing _lock; path-connect crashed on container path;
apply_no_mmap interpolated synchronous/busy_timeout_ms into PRAGMA
f-strings unjudged (OFF downgrade, garbage); connect_no_mmap took
NaN timeout / "false" check_same_thread; db_guard crashed with
AttributeError/TypeError on container sql/db/base_dir instead of a
neutral DbGuardError, and coerced str/bool/float caps and NaN/inf
timeouts into judge facts.
"""
import sqlite3
import threading

import pytest

from src.common.sqlite_no_mmap import apply_no_mmap, connect_no_mmap
from src.common.sqlite_store import (
    SqliteCloseMixin,
    SqlitePathConnectMixin,
    ensure_column,
    is_sqlite_file,
    open_sqlite_schema,
)
from src.tech_ops.db_guard import DbGuardError, query


def test_is_sqlite_file_garbage_reads_false(tmp_path):
    real = tmp_path / "a.db"
    conn = sqlite3.connect(real)
    conn.execute("create table t(x)")
    conn.commit()
    conn.close()
    assert is_sqlite_file(real) is True
    assert is_sqlite_file(str(real)) is True
    for garbage in ({"x": 1}, None, 123, True, ["a"], b"", ""):
        assert is_sqlite_file(garbage) is False


def test_open_sqlite_schema_shapes(tmp_path):
    lock, conn = open_sqlite_schema(
        str(tmp_path / "sub" / "a.db"), "create table t(x)")
    conn.close()
    for path, schema in (({"x": 1}, "create table t(x)"),
                         (None, "create table t(x)"),
                         (123, "create table t(x)"),
                         ("", "create table t(x)"),
                         (":memory:", {"x": 1}),
                         (":memory:", ""),
                         (":memory:", None)):
        with pytest.raises(ValueError):
            open_sqlite_schema(path, schema)


def test_ensure_column_shapes():
    conn = sqlite3.connect(":memory:")
    conn.execute("create table t(A)")
    ensure_column(conn, "t", "a", "TEXT")  # case-variant: exists
    ensure_column(conn, "t", "b", "TEXT NOT NULL DEFAULT ''")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(t)")]
    assert cols == ["A", "b"]
    for table, column, ddl in (
            ("t; DROP TABLE t", "c", "TEXT"),
            ("t", "c d", "TEXT"),
            ("t", "c", ""),
            ("t", "c", "TEXT; DROP TABLE t"),
            ({"x": 1}, "c", "TEXT"),
            ("t", None, "TEXT")):
        with pytest.raises(ValueError):
            ensure_column(conn, table, column, ddl)
    with pytest.raises(ValueError):
        ensure_column({"x": 1}, "t", "c", "TEXT")
    assert conn.execute(
        "select name from sqlite_master where name='t'").fetchone()


def test_close_and_path_connect_garbage():
    class Store(SqliteCloseMixin):
        pass

    store = Store()
    store._lock = threading.RLock()
    store._conn = "garbage"
    store.close()  # garbage conn: cleared, no crash
    assert store._conn is None
    Store().close()  # missing lock/conn: no crash

    class PathStore(SqlitePathConnectMixin):
        pass

    path_store = PathStore()
    for garbage in ({"x": 1}, None, 123, ""):
        path_store.path = garbage
        with pytest.raises(ValueError):
            path_store._connect()
    path_store.path = ":memory:"
    path_store._connect().close()


def test_no_mmap_pragma_shapes_judged_before_sidecar():
    conn = sqlite3.connect(":memory:")
    for kwargs in ({"synchronous": "OFF"},
                   {"synchronous": "NORMAL; DROP TABLE t"},
                   {"synchronous": {"x": 1}},
                   {"synchronous": ""},
                   {"busy_timeout_ms": -5},
                   {"busy_timeout_ms": "0"},
                   {"busy_timeout_ms": True},
                   {"busy_timeout_ms": 10 ** 20},
                   {"busy_timeout_ms": float("nan")}):
        with pytest.raises(ValueError):
            apply_no_mmap(conn, **kwargs)
    conn.close()


def test_connect_no_mmap_shapes_judged_before_sidecar():
    for args, kwargs in (({"x": 1}, {}), (None, {}), (123, {}),
                         ("", {}),
                         (":memory:", {"timeout": float("nan")}),
                         (":memory:", {"timeout": float("inf")}),
                         (":memory:", {"timeout": -1}),
                         (":memory:", {"timeout": "30"}),
                         (":memory:", {"check_same_thread": "false"}),
                         (":memory:", {"synchronous": "OFF"})):
        with pytest.raises(ValueError):
            connect_no_mmap(args, **kwargs)


def test_db_guard_garbage_shapes_neutral(tmp_path):
    space = tmp_path / "s1"
    space.mkdir()
    conn = sqlite3.connect(space / "a.db")
    conn.execute("create table t(x)")
    conn.commit()
    conn.close()
    for sql, db, base in (({"x": 1}, "a.db", tmp_path),
                          (123, "a.db", tmp_path),
                          ("select 1", {"x": 1}, tmp_path),
                          ("select 1", None, tmp_path),
                          ("select 1", "a.db", {"x": 1}),
                          ("select 1", "a.db", None)):
        with pytest.raises(DbGuardError):
            query("s1", db, sql, base_dir=base)
