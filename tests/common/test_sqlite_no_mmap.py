"""Tests for src/common/sqlite_no_mmap.py (charter decision 2, base).

The base rule: no gateway SQLite store may run WAL mode, because WAL
memory-maps the -shm file and a quota-exhausted writeback kills the process
with SIGBUS (closing/r1/GATEWAY-LOAD-DEATH-DIAGNOSIS.md).
"""

import os
import sqlite3

import pytest

from src.common.sqlite_no_mmap import apply_no_mmap, connect_no_mmap, journal_mode


def test_connect_no_mmap_shape(tmp_path):
    path = str(tmp_path / "store.db")
    conn = connect_no_mmap(path)
    try:
        assert journal_mode(conn) == "delete"
        assert conn.execute("PRAGMA mmap_size").fetchone()[0] == 0
        assert conn.execute("PRAGMA synchronous").fetchone()[0] == 1  # NORMAL
        conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
        conn.execute("INSERT INTO t (v) VALUES ('x')")
        conn.commit()
    finally:
        conn.close()
    # No WAL sidecar files may exist after writes: no -shm to mmap, no -wal.
    assert not os.path.exists(path + "-shm")
    assert not os.path.exists(path + "-wal")


def test_apply_no_mmap_moves_wal_db_to_delete_without_data_loss(tmp_path):
    # A legacy WAL database keeps its committed rows when moved to DELETE:
    # SQLite checkpoints the WAL itself on the mode switch.
    path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.execute("INSERT INTO t (v) VALUES ('keep-me')")
    conn.commit()
    conn.close()

    conn2 = sqlite3.connect(path)
    try:
        assert apply_no_mmap(conn2) == "delete"
        assert journal_mode(conn2) == "delete"
        rows = conn2.execute("SELECT v FROM t").fetchall()
        assert rows == [("keep-me",)]
        conn2.execute("INSERT INTO t (v) VALUES ('after')")
        conn2.commit()
    finally:
        conn2.close()
    assert not os.path.exists(path + "-shm")
    assert not os.path.exists(path + "-wal")
    conn3 = sqlite3.connect(path)
    try:
        assert [r[0] for r in conn3.execute("SELECT v FROM t ORDER BY id")] == [
            "keep-me",
            "after",
        ]
    finally:
        conn3.close()


def test_apply_no_mmap_is_idempotent(tmp_path):
    path = str(tmp_path / "store.db")
    conn = connect_no_mmap(path)
    try:
        assert apply_no_mmap(conn) == "delete"
        assert apply_no_mmap(conn) == "delete"
    finally:
        conn.close()


def test_apply_no_mmap_keeps_synchronous_override(tmp_path):
    path = str(tmp_path / "store.db")
    conn = sqlite3.connect(path)
    try:
        apply_no_mmap(conn, synchronous="FULL")
        assert conn.execute("PRAGMA synchronous").fetchone()[0] == 2  # FULL
    finally:
        conn.close()


def test_apply_no_mmap_reads_back_and_fails_loud(tmp_path):
    # If the mode cannot be moved (e.g. the connection is broken), the
    # helper must raise rather than let the caller silently stay on WAL.
    path = str(tmp_path / "store.db")
    conn = sqlite3.connect(path)
    conn.close()
    with pytest.raises(Exception):
        apply_no_mmap(conn)


def test_apply_no_mmap_accepts_memory_db():
    # An in-memory database reports journal_mode=memory and has no -shm
    # file on disk at all -- nothing to mmap, so it is accepted as-is
    # (MemoryKernel(db_path=":memory:") hit this; see
    # test_real_kernel_clear_still_removes_whole_profile).
    conn = sqlite3.connect(":memory:")
    try:
        assert apply_no_mmap(conn) == "memory"
        assert journal_mode(conn) == "memory"
        conn.execute("CREATE TABLE t (v TEXT)")
        conn.execute("INSERT INTO t (v) VALUES ('x')")
        conn.commit()
        assert conn.execute("SELECT v FROM t").fetchone()[0] == "x"
    finally:
        conn.close()

