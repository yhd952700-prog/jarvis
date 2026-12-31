"""Dual-engine backup retention core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
import time

import pytest


def _oneshot():
    from src.dual_engine.backup_retention import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.backup_retention as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _manager(tmp_path, policy):
    from src.backup.backup_manager import BackupManager, BackupSource

    source = tmp_path / "src"
    source.mkdir(exist_ok=True)
    (source / "a.txt").write_text("x", encoding="utf-8")
    return BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.CONFIG: source},
        retention_policy=policy,
    )


def test_count_retention_through_ts_core(ts_core, tmp_path):
    from src.backup.backup_manager import (
        BackupType,
        BackupRetentionPolicy,
        RetentionPolicyType,
    )

    manager = _manager(tmp_path, BackupRetentionPolicy(
        policy_type=RetentionPolicyType.COUNT_BASED,
        max_backups=3,
        always_keep_full=False,
    ))
    for _ in range(5):
        manager.create_backup(backup_type=BackupType.FULL)
        time.sleep(0.01)
    assert len(manager.list_backups()) == 3


def test_time_retention_and_keep_full_through_ts_core(ts_core, tmp_path):
    from src.backup.backup_manager import (
        BackupType,
        BackupRetentionPolicy,
        RetentionPolicyType,
    )

    manager = _manager(tmp_path, BackupRetentionPolicy(
        policy_type=RetentionPolicyType.TIME_BASED,
        max_age_days=1,
        always_keep_full=True,
    ))
    meta = manager.create_backup(backup_type=BackupType.FULL)
    meta.timestamp = time.time() - 2 * 86400
    # Old but the newest (only) full archive: kept.
    assert manager.prune_old_backups() == 0
    assert len(manager.backups) == 1


def test_core_unavailable_fails_closed_deletes_nothing(monkeypatch, tmp_path):
    import src.dual_engine.backup_retention as contract
    from src.backup.backup_manager import (
        BackupType,
        BackupRetentionPolicy,
        RetentionPolicyType,
    )
    from src.dual_engine.computer import SidecarUnavailableError

    manager = _manager(tmp_path, BackupRetentionPolicy(
        policy_type=RetentionPolicyType.COUNT_BASED,
        max_backups=7,
        always_keep_full=False,
    ))

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    # Seed one completed backup, tighten the cap, then prune
    # with the core down: raise, delete nothing.
    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    manager.create_backup(backup_type=BackupType.FULL)
    assert len(manager.backups) == 1
    manager.retention_policy.max_backups = 0
    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(SidecarUnavailableError):
        manager.prune_old_backups()
    assert len(manager.backups) == 1


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.backup_retention import (
        GLOBAL_SPACE,
        BackupRetentionRefusalError,
    )

    with pytest.raises(BackupRetentionRefusalError) as caught:
        ts_core.call("apply", GLOBAL_SPACE, {
            "backup_retention_space_id": "other-space",
            "entries": [],
        })
    assert caught.value.reason == "space_mismatch"
