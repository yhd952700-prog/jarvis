"""Periodic audit backup generation (P1 leftover from quarantine fix).

Recovery could verify+restore ``<db>.backup`` but nothing generated it
periodically, so quarantine found ``restored_from_backup=None``. These tests
pin the producer contract:

  * online consistent snapshot (VACUUM INTO) verified before install
    (integrity + chain_state tail reconciled with audit_events);
  * never rewind the restore source behind the current verified backup;
  * corrupt backup is replaced, never selected as a restore source;
  * transient IOERR (quota) backs off, keeps the previous backup, never
    quarantines, never reports fake success;
  * retention bounded by generations/age, newest never pruned;
  * status observable via backup_status()/get_stats()["backup"] and the
    sidecar, seeded across restart;
  * periodic trigger rides the existing maintenance tick (_prune_now).
"""
import json
import os
import pathlib
import sqlite3
import time

import pytest

from src.kernels import audit as audit_mod
from src.kernels.audit import AuditEventType, AuditScope, AuditStore


def _make_store(tmp_path, monkeypatch, name="audit.db", events=5, **env):
    # Periodic producer off during setup appends so the background
    # maintenance tick cannot race the assertions; tests drive
    # run_backup_now/_maybe_backup explicitly.
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", "0")
    for key, value in env.items():
        monkeypatch.setenv(key, str(value))
    db = str(tmp_path / name)
    store = AuditStore(db_path=db)
    store.initialize()
    for i in range(events):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": i}, f"c{i}")
    store.wait_for_background_prune(timeout=10)
    return store, db, db + ".backup"


def _tail(path):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        row = conn.execute(
            "SELECT last_seq, last_hash FROM chain_state WHERE id = 1"
        ).fetchone()
        return row
    finally:
        conn.close()


def test_generates_verified_backup_with_observable_status(
        tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=5)
    assert not os.path.exists(backup)

    status = store.run_backup_now(force=True)

    assert status["ok"] is True
    assert status["last_backup_seq"] == 5
    assert status["last_backup_at"] is not None
    assert status["last_error"] is None
    assert status["consecutive_failures"] == 0
    assert status["next_attempt_at"] > status["last_backup_at"]
    assert status["generations"] == 1
    # Installed file is a verified restore source with the live tail.
    probe = audit_mod._verify_backup_snapshot(backup)
    assert probe["verified"] is True
    assert probe["tail_seq"] == 5
    assert _tail(backup) == _tail(db)
    # Same interface through get_stats for the ready line.
    stats_backup = store.get_stats()["backup"]
    assert stats_backup["ok"] is True
    assert stats_backup["last_backup_seq"] == 5
    assert stats_backup["last_backup_at"] == status["last_backup_at"]
    # Sidecar persisted for restart seeding.
    sidecar = json.loads(pathlib.Path(backup + ".json").read_text())
    assert sidecar["last_backup_seq"] == 5
    assert sidecar["ok"] is True


def test_status_seeded_across_restart(tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=3)
    store.run_backup_now(force=True)
    store._conn.close()

    reopened = AuditStore(db_path=db)
    status = reopened.backup_status()
    assert status["ok"] is True
    assert status["last_backup_seq"] == 3
    assert status["last_backup_at"] is not None
    # Not due again immediately: interval gate honoured by the tick.
    reopened._backup_cfg["enabled"] = True
    mtime = os.path.getmtime(backup)
    reopened._maybe_backup()
    assert os.path.getmtime(backup) == mtime


def test_rotation_bounded_by_keep(tmp_path, monkeypatch):
    store, db, backup = _make_store(
        tmp_path, monkeypatch, events=1, JARVIS_AUDIT_BACKUP_KEEP=3)
    for i in range(5):
        store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": 100 + i}, f"r{i}")
        status = store.run_backup_now(force=True)
        assert status["ok"] is True
    assert status["generations"] == 3
    assert _tail(backup)[0] == 6          # newest is the restore source
    assert _tail(backup + ".1")[0] == 5   # previous generation
    assert _tail(backup + ".2")[0] == 4
    assert not os.path.exists(backup + ".3")


def test_age_pruning_never_deletes_newest(tmp_path, monkeypatch):
    store, db, backup = _make_store(
        tmp_path, monkeypatch, events=2,
        JARVIS_AUDIT_BACKUP_KEEP=10, JARVIS_AUDIT_BACKUP_MAX_AGE_DAYS=1)
    store.run_backup_now(force=True)
    # Ancient rotated generations, and an ancient current backup: age
    # pruning may drop the rotations but never the latest restore source.
    for suffix in (".1", ".2"):
        pathlib.Path(backup + suffix).write_bytes(b"old generation")
    old = time.time() - 10 * 86400
    for path in (backup, backup + ".1", backup + ".2"):
        os.utime(path, (old, old))

    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                    "ok", {"i": 9}, "c9")
    status = store.run_backup_now(force=True)

    assert status["ok"] is True
    assert os.path.exists(backup)
    assert _tail(backup)[0] == 3
    # The pre-existing current rotated to .1 (fresh install replaced it);
    # the ancient .2 was age-pruned, not kept forever.
    assert not os.path.exists(backup + ".2")


def test_corrupt_backup_replaced_and_never_restored(tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=4)
    pathlib.Path(backup).write_bytes(b"not a database" * 100)

    status = store.run_backup_now(force=True)
    assert status["ok"] is True
    assert audit_mod._verify_backup_snapshot(backup)["verified"] is True
    store._conn.close()

    # Corrupt main + corrupt backup: recovery must segment, never restore
    # the corrupt backup as if it were evidence.
    pathlib.Path(db).write_bytes(b"not a database" * 100)
    pathlib.Path(backup).write_bytes(b"also not a database" * 100)
    recovered = AuditStore(db_path=db)
    recovered.initialize()
    stats = recovered.get_stats()
    assert stats["evidence_status"] == "segmented"
    assert stats["segment"]["kind"] == "segment_after_quarantine"
    assert stats["segment"]["restored_from"] is None
    ok, _n = recovered.verify_integrity()
    assert ok is True


def test_old_seq_snapshot_refused_no_rewind(tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=10)
    assert store.run_backup_now(force=True)["last_backup_seq"] == 10
    store._conn.close()

    # A fresh genesis DB pointed at the same backup path (e.g. DB reset):
    # its snapshot tail (2) is behind the verified backup tail (10) and
    # must not rewind the restore source.
    fresh_db = str(tmp_path / "fresh.db")
    fresh = AuditStore(db_path=fresh_db, backup_path=backup)
    fresh.initialize()
    for i in range(2):
        fresh.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                        "ok", {"i": i}, f"f{i}")
    fresh.wait_for_background_prune(timeout=10)

    status = fresh.run_backup_now(force=True)
    assert status["ok"] is False
    assert "rewind" in status["last_error"]
    assert status["last_backup_seq"] == 10  # previous success still reported
    assert _tail(backup)[0] == 10           # restore source untouched


def test_ioerr_backs_off_keeps_backup_no_quarantine(tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=3)
    assert store.run_backup_now(force=True)["ok"] is True
    before = pathlib.Path(backup).read_bytes()

    def _quota_vacuum(src, dst, **kw):
        exc = sqlite3.OperationalError("disk I/O error")
        exc.sqlite_errorcode = 778  # SQLITE_IOERR_WRITE (quota EDQUOT)
        raise exc

    monkeypatch.setattr(audit_mod, "vacuum_into", _quota_vacuum)
    status = store.run_backup_now(force=True)

    assert status["ok"] is False  # never fake success
    assert "SQLITE_IOERR" in status["last_error"]
    assert status["consecutive_failures"] == 1
    assert status["next_attempt_at"] > time.time()
    assert status["last_backup_seq"] == 3
    assert pathlib.Path(backup).read_bytes() == before  # previous kept
    assert store._last_quarantine_dir is None            # never quarantined
    # Store still fully usable; next tick inside backoff is a no-op.
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                    "ok", {"i": 7}, "c7")
    store._backup_cfg["enabled"] = True
    store._maybe_backup()
    assert store.backup_status()["consecutive_failures"] == 1


def test_torn_anchor_snapshot_not_verified(tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=3)
    store.run_backup_now(force=True)
    # Tamper the anchor away from the rows: integrity_check still passes,
    # tail reconciliation must reject it as a restore source.
    conn = sqlite3.connect(backup)
    conn.execute(
        "UPDATE chain_state SET last_hash = 'deadbeef' WHERE id = 1")
    conn.commit()
    conn.close()
    probe = audit_mod._verify_backup_snapshot(backup)
    assert probe["status"] == "ok"
    assert probe["verified"] is False
    assert "tail_hash" in probe["verify_error"]


def test_periodic_tick_rides_maintenance_and_respects_interval(
        tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=2)
    assert not os.path.exists(backup)
    store._backup_cfg["enabled"] = True

    store._prune_now()  # the existing background maintenance pass
    assert os.path.exists(backup)
    assert store.backup_status()["last_backup_seq"] == 2

    # Inside the interval the tick does not rewrite the backup.
    mtime = os.path.getmtime(backup)
    store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                    "ok", {"i": 5}, "c5")
    store._maybe_backup()
    assert os.path.getmtime(backup) == mtime
    assert store.backup_status()["last_backup_seq"] == 2


def test_disabled_producer_makes_no_backup(tmp_path, monkeypatch):
    store, db, backup = _make_store(tmp_path, monkeypatch, events=2)
    assert store.backup_status()["enabled"] is False
    store._prune_now()
    store._maybe_backup()
    assert not os.path.exists(backup)
    assert store.backup_status()["ok"] is False
    assert store.backup_status()["last_backup_at"] is None
