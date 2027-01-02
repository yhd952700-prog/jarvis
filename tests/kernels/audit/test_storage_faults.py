"""Storage-fault resilience for the audit store.

Extends the transient-fault recovery in ``test_write_retry.py`` with the
storage faults that are NOT ordinary lock contention:

  * SQLITE_FULL (13)  -- disk / database full: retry (bounded), then fail
    closed with a CLEAR error so evidence is never silently dropped.
  * SQLITE_IOERR (10, incl. 778 IOERR_WRITE from quota exhaustion) --
    transient: bounded backoff retry, then AuditIOError. NEVER quarantined.
  * SQLITE_CORRUPT (11) / SQLITE_NOTADB (26) -- quarantined ONLY after an
    integrity_check re-verification confirms damage; recovery restores a
    verified backup or anchors a new segment past the quarantined tail and
    always leaves a live connection (never a closed handle).

And a multi-process test that KILLS a writer mid-transaction and verifies the
other writer recovers with the chain invariant intact -- using POLLING for the
kill instead of a fixed ``sleep`` so it is not timing-fragile.

None of these tests touch the production ``audit_store.db``; every test uses a
throwaway temp database.
"""
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import time

import pytest

from src.kernels.audit import (
    AuditCorruptionError,
    AuditDiskFullError,
    AuditIOError,
    AuditUnavailableError,
    AuditEventType,
    AuditScope,
    AuditStore,
)
from src.kernels import audit as audit_mod

SQLITE_BUSY = 5
SQLITE_READONLY = 8
SQLITE_IOERR = 10
SQLITE_CORRUPT = 11
SQLITE_FULL = 13

ROOT = pathlib.Path(__file__).resolve().parents[3]


# --------------------------------------------------------------------------- #
# Fault injection (same deterministic technique as test_write_retry.py)
# --------------------------------------------------------------------------- #
class _FlakyConnection:
    """Wrap a real connection and fail the first N BEGIN statements with a
    chosen SQLite result code. Deterministic -- no timing luck involved."""

    def __init__(self, real, fail_code, fail_times,
                 exc_cls=sqlite3.OperationalError):
        self._real = real
        self._fail_code = fail_code
        self._fail_times = fail_times
        self._exc_cls = exc_cls
        self.begin_calls = 0

    def execute(self, sql, *args):
        if sql.strip().upper().startswith("BEGIN"):
            self.begin_calls += 1
            if self.begin_calls <= self._fail_times:
                exc = self._exc_cls(
                    f"injected fault code={self._fail_code}")
                exc.sqlite_errorcode = self._fail_code
                raise exc
        return self._real.execute(sql, *args)

    def commit(self):
        return self._real.commit()

    def rollback(self):
        return self._real.rollback()

    def __getattr__(self, name):
        return getattr(self._real, name)


def _install_fault(store, fail_code, fail_times, **kw):
    proxy = _FlakyConnection(store._conn, fail_code, fail_times, **kw)
    store._conn = proxy
    return proxy


def _rows(db):
    conn = sqlite3.connect(db)
    try:
        seqs = [r[0] for r in
                conn.execute("SELECT seq FROM audit_events ORDER BY seq")]
    finally:
        conn.close()
    return seqs


# --------------------------------------------------------------------------- #
# (a) disk-full / READONLY retried, then fails closed with a CLEAR error
# --------------------------------------------------------------------------- #
def test_disk_full_is_retried_then_fails_closed_with_clear_error(tmp_path):
    """SQLITE_FULL must be retried a bounded number of times, then fail closed
    with a CLEAR AuditDiskFullError -- the event is NOT written, so no silent
    data loss."""
    db = str(tmp_path / "full.db")
    store = AuditStore(db_path=db)
    store.initialize()
    proxy = _install_fault(store, SQLITE_FULL, fail_times=9999)

    with pytest.raises(AuditDiskFullError):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                        {"i": 0}, "c0")

    # Bounded retry, not an infinite loop.
    assert proxy.begin_calls >= 1
    assert proxy.begin_calls <= 8, "FULL must be bounded, not retried forever"
    # No silent data loss: nothing was persisted.
    assert _rows(db) == [], "a failed write must not leave a phantom event"
    # The clear error carries the cause.
    with pytest.raises(AuditDiskFullError):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                        {"i": 1}, "c1")


def test_readonly_exhaustion_fails_closed_with_a_clear_error(tmp_path, monkeypatch):
    """Complements (a): a READONLY fault that NEVER clears must fail closed --
    the retry budget is exhausted and the error is reported, not swallowed.

    We pin the poisoned handle in place (``_reopen`` is a no-op) so the injected
    fault cannot be escaped by reopening, mirroring a genuinely readonly store.
    """
    db = str(tmp_path / "ro.db")
    store = AuditStore(db_path=db)
    store.initialize()
    monkeypatch.setattr(store, "_reopen", lambda: None)
    proxy = _install_fault(store, SQLITE_READONLY, fail_times=9999)

    with pytest.raises(sqlite3.OperationalError):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                        {"i": 0}, "c0")
    assert proxy.begin_calls == audit_mod._MAX_WRITE_ATTEMPTS
    assert _rows(db) == [], "a failed write must not leave a phantom event"


# --------------------------------------------------------------------------- #
# (b) fault classification: transient I/O never quarantines; only
#     integrity-confirmed corruption does, and recovery leaves a live conn
# --------------------------------------------------------------------------- #
def test_ioerr_is_retried_not_quarantined(tmp_path):
    """SQLITE_IOERR_WRITE (778, the quota/EDQUOT shape) is transient: the
    write retries with backoff and lands; the healthy DB is NOT moved."""
    db = str(tmp_path / "ioerr.db")
    store = AuditStore(db_path=db)
    store.initialize()
    proxy = _install_fault(store, 778, fail_times=1)

    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 0}, "c0")

    assert proxy.begin_calls == 2, "IOERR must be retried, not quarantined"
    assert store._last_quarantine_dir is None
    assert _rows(db) == [1]
    assert store.get_stats()["evidence_status"] == "available"


def test_ioerr_exhaustion_fails_closed_without_quarantine(tmp_path):
    """Persistent IOERR: bounded retries, then AuditIOError -- file and
    connection untouched, so the next write succeeds when the disk does."""
    db = str(tmp_path / "ioerr2.db")
    store = AuditStore(db_path=db)
    store.initialize()
    proxy = _install_fault(store, 778, fail_times=9999)

    with pytest.raises(AuditIOError):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": 0}, "c0")
    assert proxy.begin_calls == audit_mod._MAX_WRITE_ATTEMPTS
    assert store._last_quarantine_dir is None
    assert os.path.exists(db)
    assert _rows(db) == []

    proxy._fail_times = 0
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 1}, "c1")
    assert _rows(db) == [1]
    assert store.get_stats()["total_events"] == 1


def test_unconfirmed_corruption_report_does_not_quarantine(tmp_path):
    """A CORRUPT report on a file whose integrity_check is ok must NOT
    quarantine evidence: AuditIOError, original file, store usable."""
    db = str(tmp_path / "unconfirmed.db")
    store = AuditStore(db_path=db)
    store.initialize()
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 0}, "c0")
    proxy = _install_fault(store, SQLITE_CORRUPT, fail_times=1,
                           exc_cls=sqlite3.DatabaseError)

    with pytest.raises(AuditIOError):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": 1}, "c1")
    assert proxy.begin_calls == 1, "corruption must not be retried in a loop"
    assert store._last_quarantine_dir is None
    assert _rows(db) == [1]
    # Live connection on the original file: log + stats work immediately.
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 2}, "c2")
    assert _rows(db) == [1, 2]
    assert store.get_stats()["total_events"] == 2


def _corrupt_last_page(db):
    size = os.path.getsize(db)
    off = max(4096, size - 4096)
    with open(db, "r+b") as f:
        f.seek(off)
        original = f.read(1)
        f.seek(off)
        f.write(bytes([original[0] ^ 0xFF]))


def test_confirmed_corruption_quarantines_and_segments(tmp_path):
    """Real page corruption: quarantined as a set with a reason marker,
    new segment anchored past the quarantined tail (seq never reused),
    and log/get_stats/verify work on the live connection afterwards."""
    db = str(tmp_path / "corrupt.db")
    store = AuditStore(db_path=db)
    store.initialize()
    for i in range(50):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": i}, f"c{i}")
    store._conn.close()
    _corrupt_last_page(db)

    store2 = AuditStore(db_path=db)
    store2.initialize()
    with pytest.raises(AuditCorruptionError):
        store2.check_storage_health()

    qdir = store2._last_quarantine_dir
    assert qdir is not None and os.path.isdir(qdir)
    names = os.listdir(qdir)
    assert "corrupt.db" in names, names
    marker = json.loads(
        pathlib.Path(qdir, "QUARANTINE.json").read_text())
    assert marker["reason"]["trigger"] == "SQLITE_CORRUPT"
    assert marker["reason"]["tail_seq"] == 50
    assert os.path.exists(db + ".quarantined.json")

    # Not a closed handle: stats/log/verify all work, seq continues at 52
    # (51 is the explicit segment-gap marker event).
    stats = store2.get_stats()
    assert stats["evidence_status"] == "segmented"
    assert stats["total_events"] == 1
    store2.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                     {"i": 999}, "c999")
    assert _rows(db) == [51, 52]
    ok, n = store2.verify_integrity()
    assert ok is True and n == 2
    assert store2.check_storage_health() is True


def test_quarantine_moves_full_file_set(tmp_path):
    """db + -wal + -shm + -journal move as one set (a leftover hot
    journal would be inherited by the next DB at the path), with the
    reason marker inside and a tombstone beside the original path."""
    db = str(tmp_path / "set.db")
    for suffix in ("", "-wal", "-shm", "-journal"):
        pathlib.Path(db + suffix).write_bytes(b"x")
    info = audit_mod._quarantine_and_maybe_restore(
        db, reason={"trigger": "SQLITE_CORRUPT", "tail_seq": 7})
    names = os.listdir(info["quarantine_dir"])
    for suffix in ("", "-wal", "-shm", "-journal"):
        assert "set.db" + suffix in names, names
        assert not os.path.exists(db + suffix)
    marker = json.loads(pathlib.Path(
        info["quarantine_dir"], "QUARANTINE.json").read_text())
    assert marker["reason"]["tail_seq"] == 7
    assert os.path.exists(db + ".quarantined.json")


def test_notadb_open_quarantines_and_segments(tmp_path):
    """A non-database file at the DB path (SQLITE_NOTADB at open) is
    quarantined and the store comes up segmented, not crash-looping."""
    db = str(tmp_path / "notadb.db")
    pathlib.Path(db).write_bytes(b"not a database at all" * 100)

    store = AuditStore(db_path=db)
    store.initialize()
    assert store._last_quarantine_dir is not None
    assert store.get_stats()["evidence_status"] == "segmented"
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 0}, "c0")
    ok, n = store.verify_integrity()
    assert ok is True and n == 2  # gap marker + the event


def test_corruption_restores_verified_backup(tmp_path):
    """Confirmed corruption with a verified, non-stale backup: restore,
    reopen (fence/lease rebind via _init_db), marker event, usable store."""
    db = str(tmp_path / "restore.db")
    backup = str(tmp_path / "restore.db.backup")
    healthy = AuditStore(db_path=db)
    healthy.initialize()
    for i in range(50):
        healthy.log_event(
            AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok", {"i": i},
            f"c{i}")
    # Periodic producer installs the verified restore source (it may
    # already have run on the maintenance tick at an earlier tail; force
    # one at the final tail so restore is non-stale deterministically).
    status = healthy.run_backup_now(force=True)
    assert status["ok"] is True and status["last_backup_seq"] == 50
    healthy._conn.close()
    _corrupt_last_page(db)

    store = AuditStore(db_path=db, backup_path=backup)
    store.initialize()
    with pytest.raises(AuditCorruptionError):
        store.check_storage_health()

    # 50 restored rows + 1 segment marker; chain verifies; backup kept.
    ok, n = store.verify_integrity()
    assert ok is True and n == 51
    assert store.get_stats()["evidence_status"] == "segmented"
    assert os.path.exists(backup)
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                     {"i": 999}, "c999")
    assert _rows(db)[-1] == 52


def test_fence_connection_follows_recovery(tmp_path, monkeypatch):
    """Executor fence lease holding the pre-quarantine connection is
    re-pointed at the recovered live connection, not left on a closed one."""
    import types as _types
    db = str(tmp_path / "fence.db")
    store = AuditStore(db_path=db)
    store.initialize()
    for i in range(50):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": i}, f"c{i}")
    old_conn = store._conn

    class _Lease:
        # Mirror SqliteExecutorLease.__init__ exactly, including ``lock``:
        # _follow_fence_connection re-creates the lease with the audit
        # store's append lock so the fence keeps serializing on the same
        # lock as audit writers across the rebind (run 53225934012 shard 3
        # went red when this double lagged that signature change).
        def __init__(self, conn, heartbeat_timeout=60.0, lock=None):
            self._conn = conn
            self._heartbeat_timeout = heartbeat_timeout
            self._lock = lock

    fence_mod = _types.ModuleType("src.kernels.execution.fence")
    fence_mod.SqliteExecutorLease = _Lease
    fence_mod._DEFAULT_FENCE = _types.SimpleNamespace(lease=_Lease(old_conn))
    monkeypatch.setitem(sys.modules, "src.kernels.execution.fence", fence_mod)

    store._conn.close()
    _corrupt_last_page(db)
    store2 = AuditStore(db_path=db)
    store2.initialize()
    fence_mod._DEFAULT_FENCE.lease = _Lease(store2._conn)
    with pytest.raises(AuditCorruptionError):
        store2.check_storage_health()
    assert fence_mod._DEFAULT_FENCE.lease._conn is store2._conn
    assert fence_mod._DEFAULT_FENCE.lease._conn is not old_conn
    # The re-created lease must share the store's append lock, not fall
    # back to a private one that races audit writers on the new handle.
    assert fence_mod._DEFAULT_FENCE.lease._lock is store2._lock


def test_closed_connection_self_heals(tmp_path):
    """ProgrammingError 'closed database' triggers one reopen + retry,
    for both the write path and get_stats -- never permanent degraded."""
    db = str(tmp_path / "closed.db")
    store = AuditStore(db_path=db)
    store.initialize()
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 0}, "c0")
    store._conn.close()  # external close: handle is dead, object lives

    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 1}, "c1")
    assert _rows(db) == [1, 2]
    store._conn.close()
    assert store.get_stats()["total_events"] == 2


def test_unavailable_sentinel_backoff_then_heals(tmp_path):
    """All-fail state is a sentinel (conn None + reason + backoff), not a
    closed handle: calls raise AuditUnavailableError during backoff and
    succeed after it, without a process restart."""
    db = str(tmp_path / "sentinel.db")
    store = AuditStore(db_path=db)
    store.initialize()
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 0}, "c0")
    store._close_conn_quietly()
    store._set_unavailable("test injection")
    store._reopen_not_before = time.time() + 60

    with pytest.raises(AuditUnavailableError):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": 1}, "c1")
    with pytest.raises(AuditUnavailableError):
        store.get_stats()

    store._reopen_not_before = 0
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                    {"i": 1}, "c1")
    assert store.get_stats()["total_events"] == 2
    assert store.get_stats()["evidence_status"] == "available"


def test_real_file_corruption_detected_clearly(tmp_path):
    """End-to-end: genuine corruption is quarantined (evidence preserved
    in the quarantine dir, never deleted) and the store recovers
    segmented instead of crash-looping on a closed connection."""
    db = str(tmp_path / "real.db")
    store = AuditStore(db_path=db)
    store.initialize()
    for i in range(200):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                        {"i": i}, f"c{i}")
    store._conn.close()
    _corrupt_last_page(db)

    store2 = AuditStore(db_path=db)
    store2.initialize()
    with pytest.raises(AuditCorruptionError):
        store2.check_storage_health()
    # Evidence preserved in quarantine; live DB is the new segment.
    assert os.path.exists(
        os.path.join(store2._last_quarantine_dir, "real.db"))
    assert store2.get_stats()["evidence_status"] == "segmented"
    ok, n = store2.verify_integrity()
    assert ok is True and n == 1  # segment marker only
    store2.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0, "ok",
                     {"i": 999}, "c999")
    assert _rows(db) == [201, 202]


# --------------------------------------------------------------------------- #
# (c) multi-process: KILL a writer mid-transaction, the other recovers
# --------------------------------------------------------------------------- #
_CHILD_VICTIM = """
import sys, time
sys.path.insert(0, %(root)r)
from src.kernels.audit import AuditStore, AuditEventType, AuditScope
db, prog = sys.argv[1], sys.argv[2]
store = AuditStore(db_path=db); store.initialize()
n = 0
while True:
    store.log_event(AuditEventType.STATE_CHANGE, "victim", AuditScope.L0, "ok",
                    {"i": n}, "v" + str(n))
    n += 1
    with open(prog, "w") as f:
        f.write(str(n))
"""

_CHILD_APPENDER = """
import sys
sys.path.insert(0, %(root)r)
from src.kernels.audit import AuditStore, AuditEventType, AuditScope
db, count, tag = sys.argv[1], int(sys.argv[2]), sys.argv[3]
store = AuditStore(db_path=db); store.initialize()
for i in range(count):
    store.log_event(AuditEventType.STATE_CHANGE, "proc-" + tag, AuditScope.L0,
                    "success", {"i": i, "proc": tag}, tag + "-" + str(i))
print("OK")
"""

_CHILD_APPENDER_PROG = """
import sys
sys.path.insert(0, %(root)r)
from src.kernels.audit import AuditStore, AuditEventType, AuditScope
db, count, tag, prog = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
store = AuditStore(db_path=db); store.initialize()
for i in range(count):
    store.log_event(AuditEventType.STATE_CHANGE, "proc-" + tag, AuditScope.L0,
                    "success", {"i": i, "proc": tag}, tag + "-" + str(i))
    with open(prog, "w") as f:
        f.write(str(i + 1))
print("OK")
"""


def _run_child(source, *args, timeout=180.0):
    script = source % {"root": str(ROOT)}
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-c", script, *args],
        capture_output=True, text=True, timeout=timeout, env=env,
    )


def test_killing_a_writer_mid_transaction_recovers_chain(tmp_path):
    """Kill a live writer mid-transaction and assert a sibling writer still
    recovers and the audit chain stays contiguous (no fork).

    The fragile part of the old CI was a fixed ``sleep(0.4)`` before the kill.
    Here we POLL the victim's progress file until it has committed, then POLL
    until the process is actually dead -- no fixed sleep.
    """
    db = str(tmp_path / "audit.db")
    prog = str(tmp_path / "victim.prog")

    # Seed the schema so both processes contend for the SAME database.
    AuditStore(db_path=db).initialize()

    victim = subprocess.Popen(
        [sys.executable, "-c", _CHILD_VICTIM % {"root": str(ROOT)}, db, prog],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env=dict(os.environ, PYTHONPATH=str(ROOT)),
    )

    # POLL (not sleep) until the victim has committed several events.
    deadline = time.time() + 30
    committed = 0
    while time.time() < deadline:
        try:
            committed = int(open(prog).read())
        except (FileNotFoundError, ValueError):
            committed = 0
        if committed >= 5:
            break
        time.sleep(0.01)
    if committed < 5:
        victim.kill()
        raise AssertionError("victim never made progress before kill")

    # Hard kill == process crash, while it is mid-transaction.
    victim.kill()
    # POLL (not sleep) until the victim process is actually gone.
    while victim.poll() is None and time.time() < deadline + 10:
        time.sleep(0.01)
    assert victim.poll() is not None, "victim process did not die"

    # A sibling writer appends after the kill; if it could not take over the
    # lease / WAL the chain would fork or the append would fail.
    survivor = _run_child(_CHILD_APPENDER, db, "25", "survivor")
    assert survivor.returncode == 0, survivor.stderr[-800:]
    # A brand-new process also recovers and appends more.
    rec = _run_child(_CHILD_APPENDER, db, "25", "recover")
    assert rec.returncode == 0, rec.stderr[-800:]

    # The chain invariant: seq is exactly 1..N, contiguous, no gaps / dupes.
    conn = sqlite3.connect(db)
    try:
        total = conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        seqs = [r[0] for r in
                conn.execute("SELECT seq FROM audit_events ORDER BY seq")]
    finally:
        conn.close()
    assert seqs == list(range(1, total + 1)), (
        f"chain forked under kill: seq not contiguous (len={total})")
    ok, _ = AuditStore(db_path=db).verify_integrity()
    assert ok is True


def test_concurrent_kill_and_restart_keeps_chain_invariant(tmp_path):
    """Chaos/soak flavour: several writers run at once, one is killed mid-run,
    the others finish, then the killed writer is RESTARTED as a fresh process.
    The chain must stay contiguous and verify -- a fork here would be the
    HC-01 regression."""
    db = str(tmp_path / "audit.db")
    AuditStore(db_path=db).initialize()

    n_procs, per = 3, 20
    procs, progs = [], []
    for p in range(n_procs):
        prog = str(tmp_path / f"prog{p}.txt")
        progs.append(prog)
        procs.append(subprocess.Popen(
            [sys.executable, "-c", _CHILD_APPENDER_PROG % {"root": str(ROOT)},
             db, str(per), f"p{p}", prog],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env=dict(os.environ, PYTHONPATH=str(ROOT)),
        ))

    # POLL until one writer has committed enough to be worth killing.
    deadline = time.time() + 30
    killed = -1
    while time.time() < deadline:
        for p, prog in enumerate(progs):
            try:
                v = int(open(prog).read())
            except (FileNotFoundError, ValueError):
                v = 0
            if v >= 3 and killed == -1:
                procs[p].kill()
                killed = p
                break
        if killed != -1:
            break
        time.sleep(0.01)
    if killed == -1:
        for pr in procs:
            pr.kill()
        raise AssertionError("no concurrent writer made progress to kill")

    # POLL until the killed writer is actually dead.
    while procs[killed].poll() is None and time.time() < deadline + 10:
        time.sleep(0.01)

    # Wait for the survivors.
    for p, pr in enumerate(procs):
        if p == killed:
            continue
        out, err = pr.communicate(timeout=120)
        assert pr.returncode == 0, f"writer p{p} failed: {err[-500:]}"

    # Restart the killed writer fresh -- proves recovery, not just survival.
    rec = _run_child(_CHILD_APPENDER, db, str(per), "recovered")
    assert rec.returncode == 0, rec.stderr[-800:]

    conn = sqlite3.connect(db)
    try:
        total = conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        seqs = [r[0] for r in
                conn.execute("SELECT seq FROM audit_events ORDER BY seq")]
    finally:
        conn.close()
    assert seqs == list(range(1, total + 1)), "chain forked under concurrent kill"
    ok, _ = AuditStore(db_path=db).verify_integrity()
    assert ok is True
