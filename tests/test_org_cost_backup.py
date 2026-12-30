"""Tests for cost tracking and backup modules.

Covers:
- src.cost.cost_tracker (CostRecord, Budget, CostTracker, alerts, forecasting)
- src.backup.backup_manager (BackupManager, retention, verification, restore)

(organization 旧派活面已于 2026-12-19 五家融合第五批删除，其测试段随删。)
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from src.backup.backup_manager import (
    BackupType,
    BackupSource,
    BackupStatus,
    BackupRetentionPolicy,
    RetentionPolicyType,
    BackupManager,
    RestoreStatus,
)


# =====================================================================
# Backup Manager tests
# =====================================================================


class TestBackupManager:
    def _make_source_dir(self, tmp_path, name, files):
        """Helper: create a source directory with files."""
        src_dir = tmp_path / name
        src_dir.mkdir()
        for fname, content in files.items():
            (src_dir / fname).write_text(content)
        return src_dir

    def test_create_full_backup(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config", {
            "settings.json": '{"key": "value"}',
            "config.yaml": "setting: true",
        })
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        meta = manager.create_backup(
            backup_type=BackupType.FULL,
            description="Test backup",
        )
        assert meta.status == BackupStatus.COMPLETED
        assert meta.backup_type == BackupType.FULL
        assert meta.checksum != ""
        assert meta.size_bytes > 0
        assert len(manager.backups) == 1

    def test_list_backups(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        manager.create_backup(description="first")
        manager.create_backup(description="second")
        backups = manager.list_backups()
        assert len(backups) == 2
        # Newest first
        assert backups[0].description == "second"

    def test_latest_backup(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        assert manager.latest_backup() is None
        manager.create_backup(description="first")
        latest = manager.latest_backup()
        assert latest is not None
        assert latest.description == "first"

    def test_verify_backup(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        meta = manager.create_backup()
        assert manager.verify_backup(meta.backup_id) is True
        assert manager.verify_backup("nonexistent") is False

    def test_restore_full(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config", {
            "settings.json": '{"key": "value"}',
            "config.yaml": "setting: true",
        })
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        meta = manager.create_backup()

        # Restore to a new directory
        restore_dir = tmp_path / "restored"
        result = manager.restore_backup(meta.backup_id, target_dir=restore_dir)
        assert result.success is True
        assert result.status == RestoreStatus.COMPLETED
        assert result.total_files_restored == 2
        assert BackupSource.CONFIG in result.restored_sources

        # Verify files
        assert (restore_dir / "config" / "settings.json").exists()
        assert (restore_dir / "config" / "config.yaml").exists()

    def test_restore_nonexistent(self, tmp_path):
        backup_dir = tmp_path / "backups"
        manager = BackupManager(backup_dir=backup_dir)
        result = manager.restore_backup("nonexistent")
        assert result.success is False
        assert result.status == RestoreStatus.FAILED

    def test_retention_count_based(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
            retention_policy=BackupRetentionPolicy(
                policy_type=RetentionPolicyType.COUNT_BASED,
                max_backups=3,
                always_keep_full=False,
            ),
        )
        # Create 5 backups
        for i in range(5):
            manager.create_backup(description=f"backup-{i}")
        # After retention, should have 3
        assert len(manager.backups) == 3

    def test_statistics(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        manager.create_backup(backup_type=BackupType.FULL)
        manager.create_backup(backup_type=BackupType.INCREMENTAL)
        stats = manager.get_statistics()
        assert stats.total_backups == 2
        assert stats.full_backups == 1
        assert stats.incremental_backups == 1
        assert stats.successful_backups == 2
        assert stats.total_size_bytes > 0

    def test_generate_report(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        manager.create_backup()
        report = manager.generate_report()
        assert "statistics" in report
        assert "recent_backups" in report
        assert report["statistics"]["total_backups"] == 1

    def test_uncompressed_backup(self, tmp_path):
        backup_dir = tmp_path / "backups"
        source_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "hello"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={BackupSource.CONFIG: source_dir},
        )
        meta = manager.create_backup(compress=False)
        assert meta.compressed is False
        assert manager.verify_backup(meta.backup_id) is True

    def test_selective_restore(self, tmp_path):
        backup_dir = tmp_path / "backups"
        config_dir = self._make_source_dir(tmp_path, "config",
                                           {"a.txt": "config"})
        memory_dir = self._make_source_dir(tmp_path, "memory",
                                           {"b.txt": "memory"})
        manager = BackupManager(
            backup_dir=backup_dir,
            source_paths={
                BackupSource.CONFIG: config_dir,
                BackupSource.MEMORY_DATA: memory_dir,
            },
        )
        meta = manager.create_backup(
            sources=[BackupSource.CONFIG, BackupSource.MEMORY_DATA]
        )

        # Restore only config
        restore_dir = tmp_path / "restored"
        result = manager.restore_backup(
            meta.backup_id,
            sources=[BackupSource.CONFIG],
            target_dir=restore_dir,
        )
        assert result.success is True
        assert result.total_files_restored == 1
        assert BackupSource.CONFIG in result.restored_sources
        assert BackupSource.MEMORY_DATA not in result.restored_sources
