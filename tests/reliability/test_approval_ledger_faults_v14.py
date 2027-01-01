"""Route I/J v14: approval-ledger fault expansion.

Measured fault found by probe (2026-12-31): with the ledger DB
under an exclusive lock, approve() hung >120s. Root cause:
apply_no_mmap's journal probe/switch waits on the connection
busy handler, so the connect timeout (10s here, 30s default)
multiplied by the 20 judged switch attempts, twice per decide
(refresh connect + persist connect). Fix: busy_timeout=0 for
probe/switch, final pragma sequence restores the real value;
the 20x100ms retry is the whole bound.

Covered here, all true-run against a real on-disk ledger:
- locked ledger: decide fails bounded + fail-closed (pending,
  ApprovalPersistError), retry after unlock succeeds;
- two workflow instances deciding opposite ways concurrently:
  exactly one decision lands, reloaded status is the winner;
- audit store down: decide returns None, stays pending,
  succeeds after audit recovers;
- hard-kill (-9) a child mid submit-loop: ledger integrity
  ok on reload, every persisted row readable and decidable;
- connect_no_mmap under exclusive lock raises bounded.
"""
from __future__ import annotations

import os
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from src.ai.approval import ApprovalPersistError, ApprovalWorkflow
from src.common.sqlite_no_mmap import connect_no_mmap

ROOT = Path(__file__).resolve().parents[2]


class _Audit:
    def __init__(self):
        self.events = []
        self.fail = False

    def log_event(self, **kw):
        if self.fail:
            raise RuntimeError("audit down")
        self.events.append(kw)


def _workflow(db):
    return ApprovalWorkflow(audit_store=_Audit(), persist_path=db)


def test_locked_ledger_decide_bounded_fail_closed(tmp_path):
    db = tmp_path / "a.db"
    wf = _workflow(db)
    req = wf.submit("s", "act", "bot1")
    locker = sqlite3.connect(db)
    locker.execute("BEGIN EXCLUSIVE")
    locker.execute(
        "UPDATE workflow_approvals SET comment=comment"
        " WHERE approval_id=?", (req.id,))
    started = time.monotonic()
    try:
        with pytest.raises(ApprovalPersistError):
            wf.approve(req.id, "hughes")
    finally:
        elapsed = time.monotonic() - started
        locker.rollback()
        locker.close()
    # Was >120s unbounded; bound is ~2s per connect x2 + IPC.
    assert elapsed < 20, elapsed
    assert wf.status(req.id) == "pending"
    assert wf.approve(req.id, "hughes") is not None
    assert wf.status(req.id) == "approved"


def test_concurrent_opposite_decide_exactly_one_lands(tmp_path):
    db = tmp_path / "a.db"
    wf1 = _workflow(db)
    req = wf1.submit("s", "act", "bot1")
    wf2 = _workflow(db)
    results = {}

    def decide(name, fn):
        try:
            got = fn(req.id, "hughes")
            results[name] = got.status.value if got else None
        except ApprovalPersistError:
            results[name] = "persist_error"

    threads = [
        threading.Thread(target=decide, args=("approve", wf1.approve)),
        threading.Thread(target=decide, args=("reject", wf2.reject)),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    winners = [v for v in results.values()
               if v in ("approved", "rejected")]
    assert len(winners) == 1, results
    reloaded = _workflow(db)
    assert reloaded.status(req.id) == winners[0]


def test_audit_down_decide_stays_pending_then_recovers(tmp_path):
    db = tmp_path / "a.db"
    audit = _Audit()
    wf = ApprovalWorkflow(audit_store=audit, persist_path=db)
    req = wf.submit("s", "act", "bot1")
    audit.fail = True
    assert wf.approve(req.id, "hughes") is None
    assert wf.status(req.id) == "pending"
    audit.fail = False
    assert wf.approve(req.id, "hughes") is not None
    assert wf.status(req.id) == "approved"


def test_hard_kill_mid_submit_ledger_recovers(tmp_path):
    db = tmp_path / "a.db"
    script = tmp_path / "child_submit.py"
    script.write_text(
        "import sys\n"
        "sys.path.insert(0, sys.argv[2])\n"
        "from src.ai.approval import ApprovalWorkflow\n"
        "class A:\n"
        "    def log_event(self, **kw): pass\n"
        "wf = ApprovalWorkflow(audit_store=A(),"
        " persist_path=sys.argv[1])\n"
        "i = 0\n"
        "while True:\n"
        "    wf.submit(f's{i}', 'act', 'bot1'); i += 1\n")
    child = subprocess.Popen(
        [sys.executable, str(script), str(db), str(ROOT)],
        cwd=ROOT, stdout=subprocess.DEVNULL,
        stderr=open(tmp_path / "child.err", "wb"))
    try:
        # Child startup (imports + sidecar) is slow on this
        # host; kill only once real rows have landed.
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if db.exists():
                try:
                    probe = sqlite3.connect(db)
                    try:
                        landed = probe.execute(
                            "SELECT COUNT(*) FROM"
                            " workflow_approvals").fetchone()[0]
                    finally:
                        probe.close()
                    if landed >= 2:
                        break
                except sqlite3.Error:
                    pass
            time.sleep(0.5)
        else:
            raise AssertionError("child never landed a row")
    finally:
        child.send_signal(signal.SIGKILL)
        child.wait(timeout=10)
    conn = sqlite3.connect(db)
    try:
        assert conn.execute(
            "PRAGMA integrity_check").fetchone()[0] == "ok"
        rows = conn.execute(
            "SELECT COUNT(*) FROM workflow_approvals"
            " WHERE kind='ai_gate'").fetchone()[0]
    finally:
        conn.close()
    assert rows >= 1
    wf = _workflow(db)
    pending = wf.pending()
    assert len(pending) == rows
    assert wf.approve(pending[0].id, "hughes") is not None
    assert wf.status(pending[0].id) == "approved"


def test_connect_under_exclusive_lock_bounded(tmp_path):
    db = tmp_path / "a.db"
    wf = _workflow(db)
    wf.submit("s", "act", "bot1")
    locker = sqlite3.connect(db)
    locker.execute("BEGIN EXCLUSIVE")
    locker.execute("UPDATE workflow_approvals SET comment=comment")
    started = time.monotonic()
    try:
        with pytest.raises(sqlite3.OperationalError):
            connect_no_mmap(str(db), timeout=30.0)
    finally:
        elapsed = time.monotonic() - started
        locker.rollback()
        locker.close()
    assert elapsed < 10, elapsed
    # Lock released: connect works and busy_timeout restored.
    conn = connect_no_mmap(str(db), timeout=30.0)
    try:
        assert conn.execute(
            "PRAGMA busy_timeout").fetchone()[0] == 10000
        assert conn.execute(
            "PRAGMA journal_mode").fetchone()[0] == "delete"
    finally:
        conn.close()
