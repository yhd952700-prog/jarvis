"""Retention-floor external anchor: the pruned prefix needs an out-of-DB witness.

Before this, ``retention_state.pruned_through_*`` lived only inside the DB:
quarantine/replace/rollback the DB and the floor anchor travelled with it, so
a swapped-in older (or fresh-genesis) chain verified fake-green against its
own in-DB floor. The anchor file beside the DB (append-only JSONL, fsync)
survives DB quarantine/replacement and lets stats/verify refuse fake-green.
"""
from __future__ import annotations

import json
import os
import shutil

import pytest

from src.kernels.audit import AuditEventType, AuditScope, AuditStore
from src.kernels.audit.retention_anchor import (
    AnchorCorruptError,
    anchor_path_for,
    read_anchors,
)


def _store(tmp_path, monkeypatch, name="audit.db"):
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_ENABLED", "1")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_DAYS", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_ROWS", "20")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_BYTES", "0")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MIN_KEEP", "5")
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_MAX_DELETE", "50")
    return AuditStore(str(tmp_path / name))


def _log(store, count, start=0):
    for i in range(start, start + count):
        store.log_event(
            AuditEventType.POLICY_EVAL, "user-1", AuditScope.L0, "allow",
            {"i": i})


def _pruned_store(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _log(store, 60)
    for _ in range(3):
        store._prune_once()
    floor, floor_hash, _ = store._retention_state(store._conn)
    assert floor > 0 and floor_hash
    return store, floor, floor_hash


def test_prune_writes_external_anchor_and_status_ok(tmp_path, monkeypatch):
    store, floor, floor_hash = _pruned_store(tmp_path, monkeypatch)
    path = anchor_path_for(store._db_path)
    assert os.path.dirname(path) == str(tmp_path)
    records = read_anchors(path)
    assert records, "prune must append an out-of-DB anchor record"
    last = records[-1]
    assert last["pruned_through_seq"] == floor
    assert last["pruned_through_hash"] == floor_hash
    assert last["tail_seq"] == 60
    assert last["tail_hash"]
    assert last["ts"] > 0
    # append-only history is monotone in the floor
    floors = [r["pruned_through_seq"] for r in records]
    assert floors == sorted(floors)
    status = store.retention_anchor_status()
    assert status["status"] == "ok"
    stats = store.get_stats()
    assert stats["retention_anchor"]["status"] == "ok"
    assert stats["evidence_status"] == "available"
    ok, _ = store.verify_integrity()
    assert ok is True


def test_checkpoint_writes_external_anchor(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _log(store, 30)
    result = store.verify_incremental()
    assert result["segment_verified"] is True
    records = read_anchors(anchor_path_for(store._db_path))
    assert records
    assert records[-1]["kind"] == "checkpoint"
    assert records[-1]["tail_seq"] == 30
    assert store.retention_anchor_status()["status"] == "ok"


def test_missing_anchor_is_unknown_not_fake_green(tmp_path, monkeypatch):
    # No prune, no checkpoint: nothing witnessed yet -> honest unknown,
    # but also nothing pruned, so evidence is not downgraded.
    store = _store(tmp_path, monkeypatch)
    _log(store, 5)
    status = store.retention_anchor_status()
    assert status["status"] == "unknown"
    assert store.get_stats()["evidence_status"] == "available"


def test_missing_anchor_after_prune_is_evidence_gap(tmp_path, monkeypatch):
    store, _floor, _hash = _pruned_store(tmp_path, monkeypatch)
    os.unlink(anchor_path_for(store._db_path))
    status = store.retention_anchor_status()
    assert status["status"] == "unknown"
    # pruned history with no external witness must not read available
    assert store.get_stats()["evidence_status"] == "evidence_gap"


def test_rolled_back_db_against_anchor_is_mismatch(tmp_path, monkeypatch):
    store, floor, _hash = _pruned_store(tmp_path, monkeypatch)
    db_path = store._db_path
    store._conn.close()
    # Swap in a fresh genesis DB (the quarantine/replace/rollback shape):
    # its own in-DB floor is 0 and its chain verifies against itself.
    other = _store(tmp_path, monkeypatch, name="other.db")
    _log(other, 10)
    other._conn.close()
    for suffix in ("", "-wal", "-shm", "-journal"):
        if os.path.exists(db_path + suffix):
            os.unlink(db_path + suffix)
    shutil.copyfile(str(tmp_path / "other.db"), db_path)
    reopened = AuditStore(db_path)
    status = reopened.retention_anchor_status()
    assert status["status"] == "mismatch"
    assert status["anchor"]["pruned_through_seq"] == floor
    assert reopened.get_stats()["evidence_status"] == "evidence_gap"
    ok, _ = reopened.verify_integrity()
    assert ok is False, "anchor mismatch must refuse fake-green verify"


def test_swapped_db_with_longer_tail_is_caught_by_hash_at_anchor_seq(
        tmp_path, monkeypatch):
    store, _floor, _hash = _pruned_store(tmp_path, monkeypatch)
    db_path = store._db_path
    store._conn.close()
    # A different chain that is LONGER than the anchored tail: seq counts
    # alone look fine; the hash at the anchored seq exposes the swap.
    other = _store(tmp_path, monkeypatch, name="other.db")
    _log(other, 80, start=1000)
    other._conn.close()
    for suffix in ("", "-wal", "-shm", "-journal"):
        if os.path.exists(db_path + suffix):
            os.unlink(db_path + suffix)
    shutil.copyfile(str(tmp_path / "other.db"), db_path)
    reopened = AuditStore(db_path)
    assert reopened.retention_anchor_status()["status"] == "mismatch"
    ok, _ = reopened.verify_integrity()
    assert ok is False


def test_corrupt_anchor_line_fails_closed(tmp_path, monkeypatch):
    store, _floor, _hash = _pruned_store(tmp_path, monkeypatch)
    path = anchor_path_for(store._db_path)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("{not json\n")
    with pytest.raises(AnchorCorruptError):
        read_anchors(path)
    status = store.retention_anchor_status()
    assert status["status"] == "corrupt"
    assert store.get_stats()["evidence_status"] == "evidence_gap"
    ok, _ = store.verify_integrity()
    assert ok is False


def test_anchor_records_are_valid_jsonl(tmp_path, monkeypatch):
    store, _floor, _hash = _pruned_store(tmp_path, monkeypatch)
    with open(anchor_path_for(store._db_path), encoding="utf-8") as fh:
        lines = [line for line in fh if line.strip()]
    assert lines
    for line in lines:
        record = json.loads(line)
        for key in ("pruned_through_seq", "pruned_through_hash",
                    "tail_seq", "tail_hash", "ts"):
            assert key in record
