"""Residual-C probes: ready/verify/prune fake-green beyond f4838c402.

Each test pins a tamper/gap case that must fail closed: a truncated
segment tail must not verify, a forged/future checkpoint registration
must not root coverage or suppress incremental verification, a missing
chain_state anchor must not verify, retention must progress on a
segmented (offset-seq) chain, and a content-tampered or forked backup
must not read ok.
"""
import contextlib
import os
import shutil
import sqlite3
import time

from src.kernels.audit import (
    AuditEventType,
    AuditScope,
    AuditStore,
    _verify_backup_snapshot,
)
from src.kernels.audit import verification as _verification


def _make(tmp_path, monkeypatch, events=10, name="audit.db", backup="0"):
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", backup)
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


def _sql(db, query, args=()):
    conn = sqlite3.connect(db)
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


def _insert_checkpoint(db, start, end, start_link, end_link, end_hash,
                       count, verified_at=None):
    _sql(db, "INSERT INTO verification_checkpoints(start_seq,end_seq,"
             "start_link_hash,end_link_hash,end_event_hash,event_count,"
             "verified_at,method) VALUES(?,?,?,?,?,?,?,'probe')",
         (start, end, start_link, end_link, end_hash, count,
          time.time() if verified_at is None else verified_at))


# --- segment completeness ---------------------------------------------------

def test_segment_tail_truncation_not_verified(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        _sql(db, "DELETE FROM audit_events WHERE seq >= 9")
        result = store.verify_segment(6, 10)
        assert result["verified"] is False
        assert result["failures"]
        _sql(db, "DELETE FROM audit_events WHERE seq >= 6")
        result = store.verify_segment(6, 10)
        assert result["verified"] is False
        assert result["event_count"] == 0
    finally:
        _close(store)


def test_incremental_partial_tail_deletion_not_rooted(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        assert store.verify_incremental()["rooted_at_genesis"] is True
        for i in range(10, 15):
            store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                            "ok", {"i": i}, f"c{i}")
        _sql(db, "DELETE FROM audit_events WHERE seq > 13")
        result = store.verify_incremental()
        assert result["segment_verified"] is False
        assert result["rooted_at_genesis"] is False
        assert result["new_checkpoint_id"] is None
        coverage = store.verification_coverage()
        assert coverage["rooted_at_genesis"] is False
        assert coverage["uncovered_events"] > 0
    finally:
        _close(store)


def test_incremental_all_tail_deleted_fails_not_crashes(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        assert store.verify_incremental()["segment_verified"] is True
        for i in range(10, 15):
            store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                            "ok", {"i": i}, f"c{i}")
        _sql(db, "DELETE FROM audit_events WHERE seq > 10")
        result = store.verify_incremental()
        assert result["segment_verified"] is False
        assert result["new_checkpoint_id"] is None
    finally:
        _close(store)


def test_legacy_link_strip_segment_requires_link(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        _sql(db, "UPDATE audit_events SET link_hash = NULL")
        _sql(db, "UPDATE chain_state SET last_link_hash = NULL")
        # Full content/prev-hash verification still passes (legacy chain)…
        assert store.verify_integrity()[0] is True
        # …but a cumulative-link segment cannot prove itself without links,
        # and incremental must report that instead of crashing on the
        # checkpoint write (end_link_hash is NOT NULL).
        assert store.verify_segment(1, 10)["verified"] is False
        conn = sqlite3.connect(db)
        try:
            pinpoint = _verification.verify_segment(
                conn, 1, 10, None, require_link_hash=False)
        finally:
            conn.close()
        assert pinpoint.verified is True
        result = store.verify_incremental()
        assert result["segment_verified"] is False
        assert result["new_checkpoint_id"] is None
    finally:
        _close(store)


# --- checkpoint registration forgery ----------------------------------------

def test_forged_checkpoint_does_not_root_coverage(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        _sql(db, "UPDATE audit_events SET details = '{\"i\": 999}' "
                 "WHERE seq = 5")
        _insert_checkpoint(db, 1, 10, None, "bogus", "bogus", 10)
        coverage = store.verification_coverage()
        assert coverage["rooted_at_genesis"] is False
        assert coverage["uncovered_events"] > 0
        assert coverage["invalid_checkpoint_count"] >= 1
        assert coverage["uncovered_ranges"]
    finally:
        _close(store)


def test_checkpoint_wrong_count_or_start_link_invalid(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        conn = sqlite3.connect(db)
        end_link, end_hash = conn.execute(
            "SELECT link_hash, event_hash FROM audit_events "
            "WHERE seq = 10").fetchone()
        conn.close()
        _insert_checkpoint(db, 1, 10, "bogus-start", end_link, end_hash, 999)
        coverage = store.verification_coverage()
        assert coverage["rooted_at_genesis"] is False
        assert coverage["invalid_checkpoint_count"] >= 1
    finally:
        _close(store)


def test_future_checkpoint_does_not_suppress_incremental(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        _insert_checkpoint(db, 1, 999999, None, "bogus", "bogus", 999999)
        coverage = store.verification_coverage()
        assert coverage["rooted_at_genesis"] is False
        assert coverage["invalid_checkpoint_count"] >= 1
        result = store.verify_incremental()
        # The future registration is ignored and the real chain re-derived.
        assert result["segment_verified"] is True
        assert result["events_checked"] == 10
        assert result["to_seq"] == 10
        for i in range(10, 13):
            store.log_event(AuditEventType.STATE_CHANGE, "p", AuditScope.L0,
                            "ok", {"i": i}, f"c{i}")
        result = store.verify_incremental()
        assert result["segment_verified"] is True
        assert result["events_checked"] == 3
        assert result["to_seq"] == 13
    finally:
        _close(store)


def test_future_verified_at_checkpoint_is_stale_and_invalid(
        tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        assert store.verify_incremental()["segment_verified"] is True
        _sql(db, "UPDATE verification_checkpoints SET verified_at = ?",
             (time.time() + 10 * 365 * 86400,))
        coverage = store.verification_coverage()
        assert coverage["invalid_checkpoint_count"] >= 1
        assert coverage["rooted_at_genesis"] is False
        rolling = store.verify_rolling(max_age_sec=0)
        assert rolling["reverified"] or rolling["failures"]
    finally:
        _close(store)


# --- chain_state anchor ------------------------------------------------------

def test_missing_chain_state_anchor_not_verified(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch)
    try:
        _sql(db, "DELETE FROM audit_events WHERE seq > 7")
        _sql(db, "DELETE FROM chain_state")
        ok, _ = store.verify_integrity()
        assert ok is False
    finally:
        _close(store)


# --- retention on segmented / offset chains ---------------------------------

def test_prune_progresses_on_offset_seq_chain(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_ROWS", "5")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MIN_KEEP", "2")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_DELETE", "100")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_DAYS", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_BYTES", "0")
    store, db = _make(tmp_path, monkeypatch)
    _close(store)
    # Simulate a post-quarantine segment: seqs continue far past the floor.
    _sql(db, "UPDATE audit_events SET seq = seq + 100000")
    _sql(db, "UPDATE chain_state SET last_seq = last_seq + 100000")
    store = AuditStore(db_path=db)
    try:
        store._prune_now()
        conn = sqlite3.connect(db)
        seqs = [r[0] for r in conn.execute(
            "SELECT seq FROM audit_events ORDER BY seq")]
        floor = conn.execute(
            "SELECT pruned_through_seq FROM retention_state "
            "WHERE id = 1").fetchone()[0]
        conn.close()
        assert len(seqs) == 5
        assert floor == seqs[0] - 1
        assert store.verify_integrity()[0] is True
        policy = store.retention_policy()
        assert policy["pruned_through_seq"] == floor
        assert policy["pruned_events"] == 5
    finally:
        _close(store)


# --- backup chain verification / continuity / generations -------------------

def test_backup_content_tamper_not_verified(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=5, backup="1")
    try:
        assert store.run_backup_now(force=True)["ok"] is True
        _sql(db + ".backup",
             "UPDATE audit_events SET details = '{\"i\": 777}' WHERE seq = 3")
        probe = _verify_backup_snapshot(db + ".backup")
        assert probe["verified"] is False
        assert store.backup_status()["ok"] is False
    finally:
        _close(store)


def test_fork_backup_swap_not_adopted_ok(tmp_path, monkeypatch):
    store, db = _make(tmp_path, monkeypatch, events=5, backup="1")
    try:
        assert store.run_backup_now(force=True)["ok"] is True
        fork, fork_db = _make(tmp_path, monkeypatch, events=8,
                              name="fork.db", backup="1")
        _close(fork)
        shutil.copyfile(fork_db, db + ".backup")
        status = store.backup_status()
        assert status["ok"] is False
    finally:
        _close(store)


def test_backup_generations_gap_pruned_and_counted(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_KEEP", "3")
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_MAX_AGE_DAYS", "1")
    store, db = _make(tmp_path, monkeypatch, events=3, backup="1")
    try:
        assert store.run_backup_now(force=True)["ok"] is True
        for suffix in (".1", ".2"):
            path = db + ".backup" + suffix
            if os.path.exists(path):
                os.unlink(path)
        shutil.copyfile(db + ".backup", db + ".backup.2")
        old = time.time() - 10 * 86400
        os.utime(db + ".backup.2", (old, old))
        # .1 missing, .2 present: count must see it, age prune must reach it.
        assert store.backup_status()["generations"] == 2
        store._prune_backup_generations()
        assert not os.path.exists(db + ".backup.2")
    finally:
        _close(store)
