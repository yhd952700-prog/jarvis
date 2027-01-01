"""Dual-engine 245A: sqlite no-mmap judgement TS sole authority."""
from __future__ import annotations

import sqlite3

import pytest

from src.common.sqlite_no_mmap import (
    apply_no_mmap,
    connect_no_mmap,
    journal_mode,
)
from src.dual_engine.sqlite_no_mmap_judgement import build_request


def test_contract_shape():
    request = build_request("sqlite_no_mmap", "global_legacy",
                            {"phase": "initial"})
    assert request["method"] == "sqlite_no_mmap"
    assert request["space_id"] == "global_legacy"


def test_real_memory_and_file(tmp_path):
    conn = connect_no_mmap(":memory:")
    try:
        assert journal_mode(conn) == "memory"
        assert apply_no_mmap(conn) == "memory"
    finally:
        conn.close()
    path = tmp_path / "store.db"
    raw = sqlite3.connect(path)
    raw.execute("PRAGMA journal_mode=WAL")
    raw.close()
    conn = connect_no_mmap(str(path))
    try:
        assert journal_mode(conn) == "delete"
    finally:
        conn.close()


class _Cursor:
    def __init__(self, row):
        self._row = row

    def fetchone(self):
        return self._row


class _Conn:
    def __init__(self, modes, fail_switch=0):
        self.modes = list(modes)
        self.fail_switch = fail_switch
        self.sql = []

    def execute(self, sql):
        self.sql.append(sql)
        if sql == "PRAGMA journal_mode":
            return _Cursor((self.modes.pop(0),))
        if sql == "PRAGMA journal_mode=DELETE" and self.fail_switch:
            self.fail_switch -= 1
            raise sqlite3.OperationalError("database is locked")
        return _Cursor(None)


def test_switch_retry_and_pragma_order(monkeypatch):
    import src.common.sqlite_no_mmap as mod

    monkeypatch.setattr(mod.time, "sleep", lambda delay: None)
    conn = _Conn(["wal", "delete"], fail_switch=2)
    assert apply_no_mmap(conn, busy_timeout_ms=1234,
                         synchronous="FULL") == "delete"
    assert conn.sql == [
        "PRAGMA busy_timeout=0",
        "PRAGMA journal_mode",
        "PRAGMA journal_mode=DELETE",
        "PRAGMA journal_mode=DELETE",
        "PRAGMA journal_mode=DELETE",
        "PRAGMA journal_mode",
        "PRAGMA mmap_size=0",
        "PRAGMA synchronous=FULL",
        "PRAGMA busy_timeout=1234",
    ]


def test_stuck_wal_raises_and_sqlite_error_swallowed(monkeypatch):
    import src.common.sqlite_no_mmap as mod

    monkeypatch.setattr(mod.time, "sleep", lambda delay: None)
    with pytest.raises(RuntimeError, match="could not move"):
        apply_no_mmap(_Conn(["wal", "wal"]))

    class Broken:
        def execute(self, sql):
            raise sqlite3.OperationalError("nope")

    assert journal_mode(Broken()) == ""

    class Evil:
        def execute(self, sql):
            raise RuntimeError("evil execute")

    with pytest.raises(RuntimeError, match="evil execute"):
        journal_mode(Evil())
