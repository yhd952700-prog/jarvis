"""Dual-engine 107A: scenario defaults TS sole authority."""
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
    rows.append({"status": "completed", "created_at_epoch": T0,
                 "completed_at_epoch": None})
    rows.append({"status": "failed"})
    return rows


def _events():
    return [{
        "created_at": f"2026-12-{10 + i:02d}T10:00:00+00:00",
        "cost": 1.0 if i < 7 else 10.0,
        "tokens_in": 100, "tokens_out": 10,
    } for i in range(8)]


def test_derived_defaults_from_ledger_rows():
    from src.common.metrics_registry import scenario_defaults

    out = scenario_defaults(_tasks(), _events())
    defaults = out["defaults"]
    assert defaults["quantity"] == 1.0
    assert defaults["fixed_cost"] == 0.0
    assert defaults["unit_cost"] == round(17.0 / 4, 6)
    assert defaults["lead_days"] == 2.0
    assert defaults["defect_rate"] == round(1 / 5, 4)
    assert defaults["volatility"] is not None
    assert out["basis"] == {"tasks": 5, "completed": 4,
                             "usage_rows": 8, "unpriced_rows": 0}
    assert len(out["assumptions"]) == 4
    assert "不自动执行" in out["note"]


def test_empty_is_honest_none():
    from src.common.metrics_registry import scenario_defaults

    out = scenario_defaults([], [])
    defaults = out["defaults"]
    assert defaults["unit_cost"] is None
    assert defaults["lead_days"] is None
    assert defaults["lead_std_days"] is None
    assert defaults["defect_rate"] is None
    assert defaults["volatility"] is None
    assert len(out["assumptions"]) == 4


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.scenario_defaults as contract
    from src.common.metrics_registry import scenario_defaults

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        scenario_defaults(_tasks(), _events())
