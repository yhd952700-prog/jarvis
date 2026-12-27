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

from src.cost.cost_tracker import (
    CostCategory,
    CostRecord,
    Budget,
    AlertLevel,
    AggregationPeriod,
    CostTracker,
    CostForecast,
)
from src.backup.backup_manager import (
    BackupType,
    BackupSource,
    BackupStatus,
    BackupRetentionPolicy,
    RetentionPolicyType,
    BackupManager,
    RestoreStatus,
)



class TestCostRecord:
    def test_cost_record_creation(self):
        record = CostRecord(
            category=CostCategory.API_CALLS,
            amount=10.5,
            provider="openai",
        )
        assert record.amount == 10.5
        assert record.category == CostCategory.API_CALLS
        assert record.record_id.startswith("cost_")

    def test_negative_amount_raises(self):
        with pytest.raises(ValueError, match="finite and >= 0"):
            CostRecord(category=CostCategory.API_CALLS, amount=-5, provider="x")

    def test_to_dict(self):
        record = CostRecord(
            category=CostCategory.COMPUTE,
            amount=100.0,
            provider="aws",
            resource_id="i-123",
            description="EC2 instance",
        )
        d = record.to_dict()
        assert d["category"] == "compute"
        assert d["amount"] == 100.0
        assert d["provider"] == "aws"


class TestBudget:
    def test_budget_utilization(self):
        b = Budget(name="test", limit=100.0, current_spend=75.0)
        assert b.utilization == 0.75
        assert b.remaining == 25.0
        assert b.is_over_budget is False

    def test_budget_over(self):
        b = Budget(name="test", limit=100.0, current_spend=150.0)
        assert b.is_over_budget is True
        assert b.remaining == -50.0

    def test_budget_reset(self):
        b = Budget(name="test", limit=100.0, current_spend=80.0)
        b.alerts_fired.add(0.5)
        b.reset()
        assert b.current_spend == 0.0
        assert len(b.alerts_fired) == 0


class TestCostTracker:
    def test_record_cost(self):
        tracker = CostTracker()
        record = tracker.record_cost(
            category=CostCategory.API_CALLS,
            amount=25.0,
            provider="openai",
            description="GPT-4 calls",
        )
        assert record.amount == 25.0
        assert len(tracker.records) == 1

    def test_total_cost(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 10.0, "openai")
        tracker.record_cost(CostCategory.COMPUTE, 20.0, "aws")
        tracker.record_cost(CostCategory.STORAGE, 5.0, "aws")
        assert tracker.total_cost() == 35.0
        assert tracker.total_cost(category=CostCategory.API_CALLS) == 10.0
        assert tracker.total_cost(provider="aws") == 25.0

    def test_by_category(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 10.0, "openai")
        tracker.record_cost(CostCategory.COMPUTE, 20.0, "aws")
        breakdown = tracker.by_category()
        assert breakdown[CostCategory.API_CALLS] == 10.0
        assert breakdown[CostCategory.COMPUTE] == 20.0

    def test_by_provider(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 10.0, "openai")
        tracker.record_cost(CostCategory.API_CALLS, 5.0, "openai")
        tracker.record_cost(CostCategory.COMPUTE, 20.0, "aws")
        breakdown = tracker.by_provider()
        assert breakdown["openai"] == 15.0
        assert breakdown["aws"] == 20.0

    def test_budget_and_alerts(self):
        tracker = CostTracker()
        tracker.set_budget("monthly_api", 100.0, AggregationPeriod.MONTHLY,
                           CostCategory.API_CALLS)
        # Spend 60 → should fire 50% alert
        tracker.record_cost(CostCategory.API_CALLS, 60.0, "openai")
        budget = tracker.get_budget("monthly_api")
        assert budget is not None
        assert budget.current_spend == 60.0
        assert 0.5 in budget.alerts_fired
        # Should have at least one alert
        assert len(tracker.alerts) >= 1

    def test_budget_100_percent_critical(self):
        tracker = CostTracker()
        tracker.set_budget("small", 10.0)
        tracker.record_cost(CostCategory.API_CALLS, 15.0, "openai")
        alerts = tracker.recent_alerts(level=AlertLevel.CRITICAL)
        assert len(alerts) >= 1

    def test_aggregate_daily(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 10.0, "openai")
        agg = tracker.aggregate(AggregationPeriod.DAILY)
        assert len(agg) >= 1

    def test_forecast(self):
        tracker = CostTracker()
        # Add some records with different timestamps
        import time
        now = time.time()
        for i in range(5):
            ts = now - (5 - i) * 86400  # one per day
            tracker.record_cost(
                CostCategory.API_CALLS, 10.0 + i, "openai",
                timestamp=ts,
            )
        forecast = tracker.forecast_cost(AggregationPeriod.DAILY)
        assert isinstance(forecast, CostForecast)
        assert forecast.basis_points == 5
        assert forecast.projected_cost > 0

    def test_forecast_no_data(self):
        tracker = CostTracker()
        forecast = tracker.forecast_cost()
        assert forecast.projected_cost == 0.0
        assert forecast.confidence == 0.0

    def test_optimization_suggestions(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 100.0, "openai")
        tracker.record_cost(CostCategory.COMPUTE, 200.0, "aws")
        suggestions = tracker.get_optimization_suggestions()
        assert len(suggestions) >= 2
        assert any(s.category == CostCategory.API_CALLS for s in suggestions)

    def test_export_csv(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 10.0, "openai",
                            description="test")
        csv_data = tracker.to_csv()
        assert "record_id" in csv_data
        assert "api_calls" in csv_data
        assert "openai" in csv_data

    def test_export_json(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.STORAGE, 5.0, "gcp")
        json_data = tracker.to_json()
        data = json.loads(json_data)
        assert data["total_cost"] == 5.0
        assert data["total_records"] == 1
        assert "budgets" in data
        assert "by_category" in data

    def test_export_to_file(self):
        tracker = CostTracker()
        tracker.record_cost(CostCategory.API_CALLS, 10.0, "openai")
        with tempfile.TemporaryDirectory() as tmpdir:
            path = tracker.export_to_file(Path(tmpdir) / "costs.json")
            assert path.exists()
            content = json.loads(path.read_text())
            assert content["total_cost"] == 10.0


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
