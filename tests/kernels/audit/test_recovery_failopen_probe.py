"""Fail-open probes for audit recovery / backup / ready (2026-12-24).

Each test pins a tamper/race case that must fail closed: a claimed
backup that is missing/corrupt/swapped must not read ok, a segment
must not read available after its tombstone is deleted, a forged or
stale backup must not be restored over an unknown quarantined tail
(seq reuse = chain fork), and concurrent recovery must not
double-quarantine or crash the loser.
"""
import contextlib
import json
import os
import pathlib
import shutil
import sqlite3
import threading
import time

import pytest

from src.gateway.health import _audit_backup_view
from src.kernels import audit as audit_mod
from src.kernels.audit import AuditEventType, AuditScope, AuditStore


def _make(tmp_path, monkeypatch, events=5, name="audit.db", enabled="0"):
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", enabled)
    db = str(tmp_path / name)
    store = AuditStore(db_path=db)
    for i in range(events):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": i}, f"c{i}")
    store.wait_for_background_prune(timeout=10)
    return store, db


def _close(store):
    with contextlib.suppress(Exception):
        store._conn.close()


def _seqs(db):
    conn = sqlite3.connect(db)
    try:
        return [r[0] for r in conn.execute(
            "SELECT seq FROM audit_events ORDER BY seq")]
    finally:
        conn.close()


def _corrupt(db):
    pathlib.Path(db).write_bytes(b"not a database at all" * 100)


# --- 3. sidecar claims ok, backup missing/corrupt/future -------------------

@pytest.mark.parametrize("backup_kind", ["missing", "garbage", "future"])
def test_sidecar_ok_claim_without_verified_backup_not_ok(
        tmp_path, monkeypatch, backup_kind):
    store, db = _make(tmp_path, monkeypatch, events=3)
    _close(store)
    backup = db + ".backup"
    if backup_kind == "garbage":
        pathlib.Path(backup).write_bytes(b"garbage" * 100)
    ts = time.time() + (10 * 365 * 86400 if backup_kind == "future" else 0)
    pathlib.Path(backup + ".json").write_text(json.dumps({
        "ok": True, "last_backup_at": ts, "last_backup_seq": 999,
        "last_backup_hash": "f" * 64, "last_attempt_at": ts,
        "consecutive_failures": 0, "next_attempt_at": ts + 900}))
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", "1")
    reopened = AuditStore(db_path=db)
    try:
        status = reopened.backup_status()
        assert status["ok"] is False
        assert _audit_backup_view(status)["state"] != "ok"
    finally:
        _close(reopened)


def test_backup_deleted_or_swapped_live_not_ok(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=3, enabled="1")
    try:
        assert store.run_backup_now(force=True)["ok"] is True
        os.unlink(db + ".backup")
        assert store.backup_status()["ok"] is False
        assert _audit_backup_view(store.backup_status())["state"] != "ok"
    finally:
        _close(store)
    store, db = _make(tmp_path, monkeypatch, events=3, name="b.db",
                      enabled="1")
    try:
        assert store.run_backup_now(force=True)["ok"] is True
        pathlib.Path(db + ".backup").write_bytes(b"garbage" * 100)
        assert store.backup_status()["ok"] is False
    finally:
        _close(store)


def test_ready_backup_view_rejects_impossible_ok_claims():
    base = {"enabled": True, "ok": True, "last_backup_at": time.time(),
            "last_backup_seq": 5, "interval_sec": 900, "generations": 1}
    assert _audit_backup_view(base)["state"] == "ok"
    assert _audit_backup_view({**base, "generations": 0})["state"] != "ok"
    assert _audit_backup_view(
        {**base, "last_backup_at": time.time() + 86400})["state"] != "ok"
    assert _audit_backup_view(
        {**base, "last_backup_seq": None})["state"] != "ok"


# --- 2. tombstone / QUARANTINE.json deletion or tampering ------------------

def test_segment_still_segmented_after_tombstone_and_qdir_deleted(
        tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=5)
    _close(store)
    _corrupt(db)
    seg = AuditStore(db_path=db)
    qdir = seg._last_quarantine_dir
    assert seg.get_stats()["evidence_status"] == "segmented"
    _close(seg)
    os.unlink(db + ".quarantined.json")
    shutil.rmtree(qdir)
    reopened = AuditStore(db_path=db)
    try:
        # The in-DB segment marker is evidence too: deleting the
        # sidecar markers must not fake-green the chain.
        assert reopened.get_stats()["evidence_status"] == "segmented"
    finally:
        _close(reopened)


def test_tombstone_tail_tamper_ignored_when_quarantined_db_readable(
        tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=5)
    _close(store)
    qdir = db + ".quarantine-9999999999999"
    os.makedirs(qdir)
    shutil.move(db, os.path.join(qdir, "audit.db"))
    pathlib.Path(os.path.join(qdir, "QUARANTINE.json")).write_text(
        json.dumps({"quarantine_dir": qdir,
                    "reason": {"tail_seq": 5, "tail_hash": None}}))
    pathlib.Path(db + ".quarantined.json").write_text(json.dumps(
        {"quarantine_dir": qdir,
         "reason": {"tail_seq": 1, "tail_hash": "a" * 64}}))
    reopened = AuditStore(db_path=db)
    try:
        assert reopened._segmented_info["tail_seq"] == 5
        assert _seqs(db) == [6]  # marker past real tail, no seq reuse
    finally:
        _close(reopened)


def test_tombstone_tail_tamper_markers_disagree_gap_unknown(
        tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=5)
    _close(store)
    _corrupt(db)
    seg = AuditStore(db_path=db)
    _close(seg)
    os.unlink(db)  # segment DB gone; only markers + quarantine remain
    marker = json.loads(pathlib.Path(db + ".quarantined.json").read_text())
    marker["reason"]["tail_seq"] = 1
    marker["reason"]["tail_hash"] = "a" * 64
    pathlib.Path(db + ".quarantined.json").write_text(json.dumps(marker))
    reopened = AuditStore(db_path=db)
    try:
        info = reopened._segmented_info
        assert info["gap_unknown"] is True
        assert _seqs(db)[0] > 5  # epoch anchor, never seq 2 reuse
    finally:
        _close(reopened)


# --- 1. backup swapped: empty / other-schema / forged / stale / dir --------

def _restore_trial(tmp_path, monkeypatch, make_backup):
    store, db = _make(tmp_path, monkeypatch, events=5)
    _close(store)
    make_backup(db, db + ".backup")
    _corrupt(db)  # quarantined tail unreadable (unknown)
    reopened = AuditStore(db_path=db)
    return reopened, db


def test_empty_backup_not_restored(tmp_path, monkeypatch):
    store, db = _restore_trial(
        tmp_path, monkeypatch,
        lambda db, b: pathlib.Path(b).write_bytes(b""))
    try:
        assert store._segmented_info["restored_from"] is None
        assert _seqs(db)[0] > 5
    finally:
        _close(store)


def test_other_schema_backup_not_restored(tmp_path, monkeypatch):
    def make(db, b):
        conn = sqlite3.connect(b)
        conn.execute("CREATE TABLE x (a)")
        conn.execute("INSERT INTO x VALUES (1)")
        conn.commit()
        conn.close()
    store, db = _restore_trial(tmp_path, monkeypatch, make)
    try:
        assert store._segmented_info["restored_from"] is None
        assert _seqs(db)[0] > 5
    finally:
        _close(store)


def test_forged_tail_backup_not_restored(tmp_path, monkeypatch):
    def make(db, b):
        src, src_db = _make(tmp_path, monkeypatch, events=3, name="src.db")
        _close(src)
        shutil.copy(src_db, b)
        conn = sqlite3.connect(b)
        conn.execute("UPDATE chain_state SET last_seq=999, last_hash=?",
                     ("f" * 64,))
        conn.commit()
        conn.close()
    store, db = _restore_trial(tmp_path, monkeypatch, make)
    try:
        assert store._segmented_info["restored_from"] is None
    finally:
        _close(store)


def test_old_backup_unknown_quarantined_tail_not_restored(
        tmp_path, monkeypatch):
    def make(db, b):
        src, src_db = _make(tmp_path, monkeypatch, events=2, name="src.db")
        _close(src)
        shutil.copy(src_db, b)
    store, db = _restore_trial(tmp_path, monkeypatch, make)
    try:
        # Restoring seq<=2 over an unknown tail would reuse seq 3..5
        # that exist in quarantine: fork. Segment instead, keep backup.
        assert store._segmented_info["restored_from"] is None
        assert _seqs(db)[0] > 5
        assert os.path.exists(db + ".backup")
    finally:
        _close(store)


@pytest.mark.parametrize("kind", ["directory", "symlink_dir", "hardlink"])
def test_backup_directory_symlink_hardlink_not_restored(
        tmp_path, monkeypatch, kind):
    def make(db, b):
        if kind == "directory":
            os.makedirs(b)
        elif kind == "symlink_dir":
            os.symlink(str(tmp_path), b)
        else:
            _corrupt(db)
            os.link(db, b)  # backup is the corrupt file itself
    store, db = _restore_trial(tmp_path, monkeypatch, make)
    try:
        assert store._segmented_info["restored_from"] is None
        assert store.get_stats()["evidence_status"] == "segmented"
    finally:
        _close(store)


# --- 4. integrity probe throws / malformed rows ----------------------------

def test_verify_snapshot_malformed_seq_fails_closed(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=3)
    _close(store)
    backup = db + ".backup"
    shutil.copy(db, backup)
    conn = sqlite3.connect(backup)
    conn.execute("UPDATE audit_events SET seq='abc' WHERE seq=3")
    conn.commit()
    conn.close()
    probe = audit_mod._verify_backup_snapshot(backup)
    assert probe["verified"] is False
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", "1")
    reopened = AuditStore(db_path=db)  # must not crash on load
    try:
        assert reopened.backup_status()["ok"] is False
    finally:
        _close(reopened)


def test_probe_connect_exception_is_transient(tmp_path, monkeypatch):
    path = tmp_path / "x.db"
    path.write_bytes(b"x" * 100)
    real_connect = sqlite3.connect

    def boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(audit_mod.sqlite3, "connect", boom)
    try:
        probe = audit_mod._probe_db_file(str(path))
    finally:
        monkeypatch.setattr(audit_mod.sqlite3, "connect", real_connect)
    assert probe["status"] == "transient"


def test_probe_timeout_is_transient(tmp_path, monkeypatch):
    path = str(tmp_path / "big.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE t (a TEXT)")
    conn.executemany("INSERT INTO t VALUES (?)",
                     [("x" * 200,) for _ in range(20000)])
    conn.commit()
    conn.close()
    monkeypatch.setenv("JARVIS_AUDIT_PROBE_TIMEOUT_SEC", "0.000001")
    probe = audit_mod._probe_db_file(path)
    assert probe["status"] == "transient"


# --- 5. retention floor forgery ---------------------------------------------

def test_retention_floor_wrong_hash_breaks_verification(
        tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=10)
    try:
        conn = sqlite3.connect(db)
        conn.execute("DELETE FROM audit_events WHERE seq <= 5")
        conn.execute(
            "INSERT INTO retention_state (id, pruned_through_seq, "
            "pruned_through_hash, pruned_through_link_hash, pruned_events, "
            "pruned_at) VALUES (1, 5, ?, NULL, 5, ?) "
            "ON CONFLICT(id) DO UPDATE SET pruned_through_seq=5, "
            "pruned_through_hash=excluded.pruned_through_hash",
            ("0" * 64, time.time()))
        conn.commit()
        conn.close()
        ok, _ = store.verify_integrity()
        assert ok is False
    finally:
        _close(store)


def test_retention_floor_forged_deletion_not_coverage_verified(
        tmp_path, monkeypatch):
    """A floor forged with the correct hash is indistinguishable from
    legitimate retention inside the DB alone; the honest bound is
    that coverage must NOT claim rooted/verified over the gap."""
    store, db = _make(tmp_path, monkeypatch, events=10)
    try:
        conn = sqlite3.connect(db)
        row = conn.execute(
            "SELECT event_hash, link_hash FROM audit_events WHERE seq=5"
        ).fetchone()
        conn.execute("DELETE FROM audit_events WHERE seq <= 5")
        conn.execute(
            "INSERT INTO retention_state (id, pruned_through_seq, "
            "pruned_through_hash, pruned_through_link_hash, pruned_events, "
            "pruned_at) VALUES (1, 5, ?, ?, 5, ?) "
            "ON CONFLICT(id) DO UPDATE SET pruned_through_seq=5, "
            "pruned_through_hash=excluded.pruned_through_hash, "
            "pruned_through_link_hash=excluded.pruned_through_link_hash",
            (row[0], row[1], time.time()))
        conn.commit()
        conn.close()
        cov = store.verification_coverage()
        assert cov["rooted_at_genesis"] is False
        assert cov["uncovered_events"] > 0
    finally:
        _close(store)


# --- 6. concurrency ----------------------------------------------------------

def test_concurrent_recovery_single_quarantine_both_open(
        tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=3)
    _close(store)
    _corrupt(db)
    outcomes = []

    def open_store():
        try:
            s = AuditStore(db_path=db)
            outcomes.append(("ok", s.get_stats()["evidence_status"]))
            _close(s)
        except Exception as exc:  # noqa: BLE001
            outcomes.append(("exc", type(exc).__name__))
    threads = [threading.Thread(target=open_store) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert outcomes == [("ok", "segmented"), ("ok", "segmented")]
    qdirs = [n for n in os.listdir(tmp_path) if ".quarantine-" in n]
    assert len(qdirs) == 1


def test_backup_lock_held_no_double_install(tmp_path, monkeypatch):
    from src.common.atomic_write import exclusive_file_lock
    store, db = _make(tmp_path, monkeypatch, events=3)
    store._backup_cfg["enabled"] = True
    try:
        with exclusive_file_lock(db + ".backup.lock", timeout=5):
            status = store.run_backup_now(force=True)
        assert status["ok"] is False
        assert not os.path.exists(db + ".backup")
    finally:
        _close(store)
