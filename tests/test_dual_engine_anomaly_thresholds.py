"""Dual-engine 108A: anomaly thresholds TS sole authority."""
from __future__ import annotations

import pytest

T0 = 1764547200.0


def _tasks():
    rows = []
    for cycle_h in (24, 48, 72):
        rows.append({
            "status": "completed",
            "created_at_epoch": T0,
            "completed_at_epoch": T0 + cycle_h * 3600.0,
        })
    rows.append({"status": "failed"})
    return rows


def _events():
    return [{
        "created_at": f"2026-12-{10 + i:02d}T10:00:00+00:00",
        "cost": 1.0 if i < 7 else 10.0,
        "tokens_in": 100, "tokens_out": 10,
        "model": "m1",
    } for i in range(8)]


def test_anomalies_from_ledger_rows():
    from src.common.metrics_registry import compute_metrics

    out = compute_metrics(_tasks(), _events())["anomalies"]
    assert out["daily_cost"]["status"] == "ok"
    assert out["daily_cost"]["sample_days"] == 8
    assert out["daily_cost"]["flagged_dates"] == ["2026-12-17"]
    assert out["cycle"]["status"] == "ok"
    assert out["cycle"]["sample"] == 3
    assert out["cycle"]["over_p90_count"] == 1
    assert out["load"]["overloaded"] == []


def test_empty_is_insufficient_sample():
    from src.common.metrics_registry import compute_metrics

    out = compute_metrics([], [])["anomalies"]
    assert out["daily_cost"]["status"] == "insufficient_sample"
    assert out["daily_cost"]["threshold_known_cost"] is None
    assert out["cycle"]["status"] == "insufficient_sample"
    assert out["load"] == {"threshold_open": None, "overloaded": []}


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.anomaly_thresholds as contract
    from src.common.metrics_registry import compute_metrics

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        compute_metrics(_tasks(), _events())
