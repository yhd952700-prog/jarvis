"""Dual-engine retention planning core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.retention_planning import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.retention_planning as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_parse_judges_through_ts_core(ts_core):
    from src.kernels.retention import RetentionMode, parse_policy_spec

    assert parse_policy_spec(None).mode is RetentionMode.NO_DELETE
    assert parse_policy_spec("archive_only").mode is (
        RetentionMode.ARCHIVE_ONLY)
    cfg = parse_policy_spec("DELETE_AFTER_DAYS:365")
    assert cfg.mode is RetentionMode.DELETE_AFTER_DAYS
    assert cfg.delete_after_days == 365
    assert "DERIVATIVE" in cfg.note
    with pytest.raises(ValueError, match="unknown mode 'WIPE'"):
        parse_policy_spec("WIPE")
    with pytest.raises(ValueError, match="must be positive"):
        parse_policy_spec("DELETE_AFTER_DAYS:0")


def test_capacity_judges_through_ts_core(ts_core):
    from src.kernels.retention import (
        CapacityEstimator,
        LifecycleMetadata,
        RecordClass,
    )

    est = CapacityEstimator()
    records = [LifecycleMetadata(
        record_id=f"r{i}", record_class=RecordClass.DERIVATIVE)
        for i in range(10)]
    report = est.estimate(records, 1000, 10_000)
    assert report.estimated_bytes == 10_000
    assert report.headroom_ratio == 0.0
    warnings = est.check_thresholds(report, warn_at_ratio=0.8)
    assert any("headroom" in w for w in warnings)
    assert report.warnings == warnings


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.retention_planning as contract
    from src.kernels.retention import (
        CapacityEstimator,
        CapacityReport,
        RetentionMode,
        parse_policy_spec,
    )

    class Down:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    cfg = parse_policy_spec("DELETE_AFTER_DAYS:365")
    assert cfg.mode is RetentionMode.NO_DELETE
    assert cfg.delete_after_days is None
    assert "core_unavailable" in cfg.note
    with pytest.raises(RuntimeError):
        CapacityEstimator().estimate([], 100, 1000)
    report = CapacityReport(record_count=1, storage_limit_bytes=100,
                            headroom_ratio=0.1)
    warnings = CapacityEstimator().check_thresholds(report)
    assert any("core_unavailable" in w for w in warnings)
    assert report.warnings == warnings


def test_space_envelope_guard(ts_core):
    from src.dual_engine.retention_planning import (
        RetentionPlanningRefusalError,
    )

    with pytest.raises(RetentionPlanningRefusalError) as exc:
        ts_core.call("parse_spec", "global_legacy", {
            "spec": "NO_DELETE",
            "retention_planning_space_id": "other-space",
        })
    assert exc.value.reason == "space_mismatch"
