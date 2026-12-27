"""backup-check-b guard: fake encrypted/compressed, container repr ride,
bare-string exclude char-split, garbage retention/restore shapes."""
import math
import pytest

from src.backup.auto_backup import format_backup_time
from src.backup.backup_manager import (
    BackupManager, BackupMetadata, BackupSource, BackupStatistics,
    BackupStatus, BackupType, RestoreResult, RestoreStatus,
    BackupRetentionPolicy, RetentionPolicyType,
)


def test_from_dict_fake_flags_and_containers_cleaned():
    meta = BackupMetadata.from_dict({
        "backup_id": "b1", "backup_type": "full", "sources": ["config", "config"],
        "timestamp": 1700000000, "size_bytes": -5, "checksum": ["x"],
        "compressed": "false", "encrypted": "false", "status": "completed",
        "file_path": ["/tmp/x"], "parent_backup_id": {"p": 1},
        "description": {"d": 1},
        "metadata": {"token": "sek", "approval_id": "a",
                     "encryption_format": {"bad": 1}, "keep": {"nested": {"password": "x", "ok": 1}}},
    })
    d = meta.to_dict()
    assert d["compressed"] is False and d["encrypted"] is False
    assert d["sources"] == ["config"] and d["size_bytes"] == 0
    assert d["checksum"] == "" and d["file_path"] is None
    assert d["parent_backup_id"] is None and d["description"] == ""
    assert "token" not in d["metadata"] and "approval_id" not in d["metadata"]
    assert "encryption_format" not in d["metadata"]
    assert d["metadata"]["keep"] == {"nested": {"ok": 1}}


@pytest.mark.parametrize("bad", [
    {"backup_id": {"x": 1}},
    {"backup_id": "  "},
    {"backup_id": "b", "timestamp": True},
    {"backup_id": "b", "timestamp": float("nan")},
    {"backup_id": "b", "timestamp": "1700000000"},
    {"backup_id": "b", "sources": "config"},
    {"backup_id": "b", "sources": ["banana"]},
    {"backup_id": "b", "backup_type": "banana"},
    {"backup_id": "b", "status": "banana"},
    {"backup_id": "b", "metadata": [("a", 1)]},
])
def test_from_dict_bad_shape_rejected(bad):
    with pytest.raises(ValueError):
        BackupMetadata.from_dict(bad)


def test_direct_construction_judged():
    meta = BackupMetadata(
        backup_id="b", backup_type="full", sources=["config"],
        timestamp=1700000000, status="completed")
    assert meta.backup_type is BackupType.FULL
    assert meta.sources == [BackupSource.CONFIG]
    assert meta.status is BackupStatus.COMPLETED
    for kwargs in (
        dict(backup_id=["b"], backup_type=BackupType.FULL, sources=[], timestamp=1),
        dict(backup_id="b", backup_type=BackupType.FULL, sources="config", timestamp=1),
        dict(backup_id="b", backup_type=BackupType.FULL, sources=[], timestamp=math.inf),
        dict(backup_id="b", backup_type=BackupType.FULL, sources=[], timestamp=1, encrypted="false"),
        dict(backup_id="b", backup_type=BackupType.FULL, sources=[], timestamp=1, size_bytes=-1),
    ):
        with pytest.raises(ValueError):
            BackupMetadata(**kwargs)
    # mutated-after-construction garbage does not ride to_dict
    meta.encrypted = "false"
    meta.metadata = {"token": "x", "encryption_format": "age"}
    d = meta.to_dict()
    assert d["encrypted"] is False and "token" not in d["metadata"]


def test_retention_restore_statistics_judged():
    policy = BackupRetentionPolicy(policy_type="both", max_backups=7, max_age_days=7)
    assert policy.policy_type is RetentionPolicyType.BOTH
    for kwargs in (dict(max_backups=True), dict(max_backups=-1),
                   dict(max_age_days=-1), dict(always_keep_full="false"),
                   dict(policy_type="banana")):
        with pytest.raises(ValueError):
            BackupRetentionPolicy(**kwargs)
    result = RestoreResult(success=True, backup_id="b", restored_sources=["config"],
                           status="completed")
    assert result.restored_sources == [BackupSource.CONFIG]
    assert result.status is RestoreStatus.COMPLETED
    for kwargs in (dict(success="false", backup_id="b"),
                   dict(success=True, backup_id={"b": 1}),
                   dict(success=True, backup_id="b", total_files_restored=-1),
                   dict(success=True, backup_id="b", duration_seconds=math.nan),
                   dict(success=True, backup_id="b", error_message={"e": 1})):
        with pytest.raises(ValueError):
            RestoreResult(**kwargs)
    stats = BackupStatistics(total_backups=2, oldest_backup_timestamp=1700000000)
    assert stats.to_dict()["oldest_backup_timestamp"] == 1700000000.0
    with pytest.raises(ValueError):
        BackupStatistics(total_backups=-1)
    with pytest.raises(ValueError):
        BackupStatistics(newest_backup_timestamp=float("inf"))


def test_manager_shape_judged(tmp_path):
    mgr = BackupManager(backup_dir=tmp_path / "bk", exclude_names="backups",
                        source_paths={"config": str(tmp_path)})
    assert mgr.exclude_names == frozenset({"backups"})
    assert list(mgr.source_paths) == [BackupSource.CONFIG]
    for kwargs in (dict(encryption_enabled="false"),
                   dict(compression_level="high"),
                   dict(compression_level=99),
                   dict(exclude_names=["a/b"]),
                   dict(source_paths={"banana": str(tmp_path)}),
                   dict(source_paths={BackupSource.CONFIG: 123}),
                   dict(retention_policy={"max_backups": 1}),
                   dict(encryption_key="not-bytes")):
        with pytest.raises(ValueError):
            BackupManager(backup_dir=tmp_path / "bk2", **kwargs)
    # unhashable / garbage ids never crash lookup faces
    assert mgr.get_backup({"x": 1}) is None
    assert mgr.verify_backup(["x"]) is False
    failed = mgr.restore_backup({"x": 1})
    assert failed.success is False and failed.backup_id == ""


def test_format_backup_time_judged():
    assert format_backup_time(True) == ""
    assert format_backup_time("1700000000") == ""
    assert format_backup_time(float("nan")) == ""
    assert format_backup_time(1700000000) != ""
