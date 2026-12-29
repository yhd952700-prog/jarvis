"""retention-check guards (docs/RETENTION-CHECK-20261226.md)."""
import os
os.environ.setdefault("AUDIT_DB_PATH", "/tmp/retention-check-audit.db")
import sqlite3
from pathlib import Path

import pytest

from src.kernels.retention import (
    CapacityReport, LegalHoldRegistry, LifecycleMetadata, LifecycleState,
    LocalFsColdStorage, ObjectStorageArchiveTarget, ObjectStorageConfig,
    RecordClass, RetentionConfig, RetentionManager, deserialize_lifecycle,
    migrate,
)
from src.kernels.retention.policy import RetentionDecision, RetentionPolicy


def _mgr(tmp_path, policy=None):
    return RetentionManager(config=RetentionConfig(),
                            cold_root=str(tmp_path),
                            policy=policy,
                            event_sink=lambda e, d: None)


class _DeletePolicy(RetentionPolicy):
    def decide(self, meta, config, now):
        return RetentionDecision("delete_derivative", "x",
                                 LifecycleState.PURGED, True)


def test_legal_hold_shapes_fail_closed():
    reg = LegalHoldRegistry()
    for kw in ({"reason": ["x"], "placed_by": "me"},
               {"reason": "r", "placed_by": 42},
               {"reason": "r", "placed_by": "me", "scope": ["global"]},
               {"reason": "r", "placed_by": "me", "ttl_days": "30"},
               {"reason": "r", "placed_by": "me", "ttl_days": -1},
               {"reason": "r", "placed_by": "me", "ttl_days": float("nan")},
               {"reason": "r", "placed_by": "me", "ttl_days": True}):
        with pytest.raises(ValueError):
            reg.place(**kw)
    hold = reg.place("litigation", "legal", scope="rec-1")
    assert reg.is_held("rec-1") and not reg.is_held("other")
    # snapshot / returned holds are copies: mutating them lifts nothing
    snap = reg.snapshot()
    snap[0]["expires_at"] = 0
    snap[0]["scope"] = "other"
    hold.expires_at = 0
    assert reg.is_held("rec-1")
    assert reg.release(["x"]) is False
    # legalhold-e: garbage identity fails closed under a hold
    assert reg.is_held(["rec-1"]) is True
    assert reg.holds_for("rec-1", now="now")  # garbage now: hold stays


def test_lifecycle_shapes_and_alias():
    with pytest.raises(ValueError):
        LifecycleMetadata(record_id=["a"], record_class=RecordClass.DERIVATIVE)
    with pytest.raises(ValueError):
        LifecycleMetadata(record_id="a", record_class="bogus")
    with pytest.raises(ValueError):
        LifecycleMetadata(record_id="a", record_class=RecordClass.DERIVATIVE,
                          created_at="x")
    meta = LifecycleMetadata(record_id="a", record_class="DERIVATIVE",
                             state="EXPIRED", legal_hold_ids="hold-1",
                             extra={"k": [1]})
    assert meta.record_class is RecordClass.DERIVATIVE
    assert meta.legal_hold_ids == ["hold-1"]  # bare string is one hold
    assert not meta.is_deletable()
    out = meta.to_dict()
    out["extra"]["k"].append(2)
    assert meta.extra == {"k": [1]}


def test_manager_identity_cannot_be_reclassified(tmp_path):
    mgr = _mgr(tmp_path, policy=_DeletePolicy())
    mgr.register_original("rec-1", b"orig")
    with pytest.raises(ValueError):
        mgr.register_derivative("rec-1", "rec-1", b"copy")
    with pytest.raises(ValueError):
        mgr.register_original("rec-1", b"again")
    # get() is a copy: caller cannot reclassify the stored original
    mgr.get("rec-1").record_class = RecordClass.DERIVATIVE
    assert mgr.get("rec-1").record_class is RecordClass.IMMUTABLE_ORIGINAL
    assert mgr.evaluate("rec-1").action == "keep"
    with pytest.raises(ValueError):
        mgr.register_original(["x"], b"y")
    with pytest.raises(ValueError):
        mgr.register_original("p1", "text")
    with pytest.raises(ValueError):
        RetentionManager(config="junk", cold_root=str(tmp_path))


def test_manager_hold_guard_and_archive_failure(tmp_path):
    mgr = _mgr(tmp_path, policy=_DeletePolicy())
    mgr.register_derivative("d1", "o1", b"x")
    meta = mgr.get("d1")
    assert meta is not mgr.get("d1")
    # held derivative (metadata hold ids) is never purged by any policy
    mgr._records["d1"].legal_hold_ids = ["h1"]
    assert mgr.evaluate("d1").action == "blocked_by_hold"
    assert mgr.get("d1").state is LifecycleState.HELD

    class _ArchivePolicy(RetentionPolicy):
        def decide(self, meta, config, now):
            return RetentionDecision("archive", "x",
                                     LifecycleState.ARCHIVED, False)
    blocker = tmp_path / "afile"
    blocker.write_text("x")
    mgr2 = RetentionManager(config=RetentionConfig(),
                            cold_root=str(blocker),
                            policy=_ArchivePolicy(),
                            event_sink=lambda e, d: None)
    mgr2.register_original("o9", b"x")
    decision = mgr2.evaluate("o9")  # backend failure: no fake archive
    assert decision.action == "keep"
    assert mgr2.get("o9").state is LifecycleState.ACTIVE
    assert mgr2.metrics.errors == 1


def test_migration_garbage_and_no_downgrade():
    for bad in (["x"], {}, {"record_id": ["a"]},
                {"record_id": "a", "created_at": "x"},
                {"record_id": "a", "extra": [1, 2]},
                {"record_id": "a", "schema_version": True},
                {"record_id": "a", "legal_hold_ids": {"h": 1}}):
        with pytest.raises(ValueError):
            deserialize_lifecycle(bad)
    back = deserialize_lifecycle({"record_id": "a",
                                  "legal_hold_ids": "hold-1",
                                  "record_class": "bogus"})
    assert back.legal_hold_ids == ["hold-1"]
    assert back.record_class is RecordClass.IMMUTABLE_ORIGINAL
    assert migrate({"_retention_meta_version": 99})[
        "_retention_meta_version"] == 99
    with pytest.raises(ValueError):
        migrate([1])


def test_archival_and_capacity_shapes(tmp_path):
    cold = LocalFsColdStorage(str(tmp_path))
    with pytest.raises(ValueError):
        cold.put("k", "text")
    with pytest.raises(ValueError):
        cold.put(42, b"x")
    with pytest.raises(ValueError):
        LocalFsColdStorage(42)
    assert cold.exists(["k"]) is False
    assert cold.delete(["k"]) is False

    class _Fake:
        def put(self, key, data):
            return key
    with pytest.raises(ValueError):
        ObjectStorageConfig(bucket=["b"])
    target = ObjectStorageArchiveTarget(
        ObjectStorageConfig(bucket="b", prefix="retention/"),
        backend=_Fake())
    with pytest.raises(ValueError):
        target.archive("../../etc/passwd", b"x", None)

    with pytest.raises(ValueError):
        CapacityReport(record_count=-5)
    with pytest.raises(ValueError):
        CapacityReport(headroom_ratio=float("nan"))
    report = CapacityReport(warnings="oops")
    assert report.as_dict()["warnings"] == ["oops"]


def _conv_db(tmp_path, rows):
    db = Path(tmp_path) / "c.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE conversation_turns"
                 "(seq INTEGER PRIMARY KEY, principal_id TEXT,"
                 " created_at REAL)")
    conn.executemany("INSERT INTO conversation_turns VALUES(?,?,?)", rows)
    conn.commit()
    conn.close()
    return db


def test_prune_shapes_never_unbounded(tmp_path):
    from src.data_retention import (
        prune_conversations, prune_knowledge_vectors)
    db = _conv_db(tmp_path, [(i, "p", 1000.0) for i in range(1, 6)])
    for cutoff, cap in ((2000.0, -1), (2000.0, 0), (2000.0, "x"),
                        (float("inf"), 10), (float("nan"), 10),
                        ("2000", 10), (2000.0, True)):
        with pytest.raises(ValueError):
            prune_conversations(db, cutoff, max_delete=cap)
    conn = sqlite3.connect(db)
    assert conn.execute(
        "SELECT COUNT(*) FROM conversation_turns").fetchone()[0] == 5
    conn.close()
    with pytest.raises(ValueError):
        prune_conversations(Path(tmp_path), 2000.0)

    # orphan-hash cleanup honours the same per-round cap
    kdb = Path(tmp_path) / "k.db"
    conn = sqlite3.connect(kdb)
    conn.execute("CREATE TABLE knowledge_vectors"
                 "(doc_id TEXT, updated_at TEXT)")
    conn.execute("CREATE TABLE knowledge_document_hashes"
                 "(document_id TEXT)")
    conn.executemany("INSERT INTO knowledge_document_hashes VALUES(?)",
                     [(f"doc{i}",) for i in range(50)])
    conn.commit()
    conn.close()
    res = prune_knowledge_vectors(kdb, "2020-01-01 00:00:00", max_delete=1)
    assert res["hashes"] == 1
    with pytest.raises(ValueError):
        prune_knowledge_vectors(kdb, "not-a-date", max_delete=1)


def test_prune_briefs_verdict_indexes_judged(tmp_path):
    from src.data_retention import prune_briefs

    class _FakeClient:
        def __init__(self, verdict):
            self.verdict = verdict

        def call(self, method, space, params):
            return self.verdict

    root = Path(tmp_path)
    (root / "2020-01-01.md").write_text("old")
    (root / "2999-01-01.md").write_text("future")
    for verdict in ({"expired_file_indexes": [-1],
                     "expired_run_indexes": []},
                    {"expired_file_indexes": [99],
                     "expired_run_indexes": []},
                    {"expired_file_indexes": "0",
                     "expired_run_indexes": None},
                    {"expired_file_indexes": [True],
                     "expired_run_indexes": []}):
        with pytest.raises(ValueError):
            prune_briefs(root, "2021-01-01", 10,
                         client=_FakeClient(verdict))
    assert sorted(p.name for p in root.glob("*.md")) == [
        "2020-01-01.md", "2999-01-01.md"]
    with pytest.raises(ValueError):
        prune_briefs(root, "2021-13-01", 10,
                     client=_FakeClient({"expired_file_indexes": [],
                                         "expired_run_indexes": []}))
