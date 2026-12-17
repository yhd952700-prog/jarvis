"""Store-level no-mmap regression tests (charter decision 2, base).

Every gateway SQLite store must open with journal_mode=DELETE and create
no -shm/-wal sidecar files: WAL mode memory-maps -shm and a quota-exhausted
writeback kills the process with SIGBUS
(closing/r1/GATEWAY-LOAD-DEATH-DIAGNOSIS.md). Opening each representative
store class against a scratch directory and asserting the mode + the
absence of sidecars pins the migration in place; a future re-introduction
of WAL in any of these stores fails here first.
"""

import os
import sqlite3

import pytest


def _assert_no_mmap(db_path: str) -> None:
    assert not os.path.exists(db_path + "-shm"), f"-shm exists for {db_path}"
    assert not os.path.exists(db_path + "-wal"), f"-wal exists for {db_path}"
    conn = sqlite3.connect(db_path)
    try:
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "delete", f"{db_path}: mode={mode!r}"
        assert conn.execute("PRAGMA mmap_size").fetchone()[0] == 0
    finally:
        conn.close()


def test_audit_store_no_mmap(tmp_path):
    from src.kernels.audit import AuditStore

    path = str(tmp_path / "audit_store.db")
    store = AuditStore(db_path=path)
    # Write one event so the store actually exercises its write path.
    from src.kernels.audit import AuditEventType, AuditScope

    store.log_event(
        AuditEventType.STATE_CHANGE, "test", AuditScope.L1, "success", {"k": "v"}
    )
    _assert_no_mmap(path)


def test_conversation_store_no_mmap(tmp_path):
    from src.ai.conversation_store import ConversationStore

    path = str(tmp_path / "conv.db")
    ConversationStore(db_path=path)
    _assert_no_mmap(path)


def test_workflow_store_no_mmap(tmp_path):
    from src.workflow.store import WorkflowStore

    path = str(tmp_path / "wf.db")
    WorkflowStore(path)
    _assert_no_mmap(path)


def test_local_scheduler_no_mmap(tmp_path):
    from src.tasks.local_scheduler import LocalScheduler

    path = str(tmp_path / "sched.db")
    LocalScheduler(db_path=path)
    _assert_no_mmap(path)


def test_reminder_store_no_mmap(tmp_path):
    from src.tasks.reminders import ReminderStore

    path = str(tmp_path / "reminders.db")
    ReminderStore(path)
    _assert_no_mmap(path)


def test_legacy_wal_store_migrates_on_open(tmp_path):
    # A pre-migration WAL database opened by a migrated store keeps its
    # data and comes out in DELETE mode (SQLite checkpoints the WAL on the
    # mode switch; apply_no_mmap verifies the result).
    from src.ai.conversation_store import ConversationStore

    path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE t (v TEXT)")
    conn.execute("INSERT INTO t (v) VALUES ('keep-me')")
    conn.commit()
    conn.close()

    ConversationStore(db_path=path)
    _assert_no_mmap(path)
    conn = sqlite3.connect(path)
    try:
        assert conn.execute("SELECT v FROM t").fetchall() == [("keep-me",)]
    finally:
        conn.close()
