"""verify_chain_integrity (read-only monitoring/CI entry) must refuse
fake-green when the DB contradicts its out-of-DB retention anchor --
same gate AuditStore.verify_integrity applies. Before: module entry
returned in-DB verdict only, so a rolled-back DB passed CI gates."""
from __future__ import annotations

import shutil
import sqlite3

from src.kernels.audit import AuditEventType, AuditScope, AuditStore
from src.kernels.audit import verify_chain_integrity
from src.kernels.audit.retention_anchor import anchor_path_for


def _store(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_ENABLED", "1")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_DAYS", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_ROWS", "20")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_BYTES", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MIN_KEEP", "5")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_DELETE", "50")
    return AuditStore(str(tmp_path / "audit.db"))


def _log(store, count, start=0):
    for i in range(start, start + count):
        store.log_event(AuditEventType.POLICY_EVAL, "user-1",
                        AuditScope.L0, "allow", {"i": i})


def _ro(db_path):
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only=ON")
    return conn


def test_readonly_entry_ok_when_anchor_consistent(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _log(store, 60)
    for _ in range(3):
        store._prune_once()
    conn = _ro(store._db_path)
    try:
        ok, _total = verify_chain_integrity(conn)
    finally:
        conn.close()
    assert ok is True


def test_readonly_entry_refuses_rolled_back_db(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _log(store, 30)
    backup = str(tmp_path / "backup.db")
    store._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    shutil.copyfile(store._db_path, backup)
    _log(store, 30, start=30)
    for _ in range(3):
        store._prune_once()
    floor, _h, _l = store._retention_state(store._conn)
    assert floor > 0
    # Roll the DB back; anchor file stays as witness.
    store._conn.close()
    shutil.copyfile(backup, store._db_path)
    conn = _ro(store._db_path)
    try:
        ok, _total = verify_chain_integrity(conn)
    finally:
        conn.close()
    assert ok is False, "rolled-back DB must not verify fake-green"


def test_readonly_entry_refuses_corrupt_anchor(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _log(store, 60)
    for _ in range(3):
        store._prune_once()
    with open(anchor_path_for(store._db_path), "a", encoding="utf-8") as fh:
        fh.write("{not json\n")
    conn = _ro(store._db_path)
    try:
        ok, _total = verify_chain_integrity(conn)
    finally:
        conn.close()
    assert ok is False


def test_readonly_entry_memory_db_unaffected(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _log(store, 5)
    conn = sqlite3.connect(":memory:")
    try:
        store._conn.backup(conn)
        ok, total = verify_chain_integrity(conn)
    finally:
        conn.close()
    assert ok is True and total == 5
