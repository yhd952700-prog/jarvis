"""Cost CLI judgement: TS sole authority (dual151 A)."""
from __future__ import annotations

import pytest

from src.cli.cost_commands import CostReportManager
from src.dual_engine import cost_cli as contract


def _manager() -> CostReportManager:
    manager = CostReportManager()
    manager._cost_records = [
        {"date": "2026-12-21", "category": "ai_provider",
         "amount": 0.125, "details": {}},
        {"date": "2026-12-20", "category": "storage",
         "amount": 2, "details": {}},
        {"date": "2026-12-21", "category": "ai_provider",
         "amount": 0.125, "details": {}},
    ]
    return manager


def test_contract_methods_and_envelope():
    assert frozenset({
        "overview", "breakdown", "daily", "period", "budgets",
        "create_budget", "add_alert", "alerts",
        "forecast_prepare", "forecast_finalize",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_cost_judgement_through_core(monkeypatch):
    import src.cli.cost_commands as cli

    class _FakeDateTime:
        @staticmethod
        def utcnow():
            from datetime import datetime

            return datetime(2026, 12, 21, 12, 0, 0)

        strptime = staticmethod(__import__("datetime").datetime.strptime)

    monkeypatch.setattr(cli, "datetime", _FakeDateTime)
    manager = _manager()
    overview = manager.get_overview()
    assert overview["total_cost"] == 2.25
    assert overview["today_cost"] == 0.25
    assert overview["by_category"] == {"ai_provider": 0.25, "storage": 2}
    assert isinstance(overview["by_category"]["storage"], int)
    weekly = manager.get_breakdown(period="weekly")
    assert weekly["total"] == 2.25
    daily = manager.get_daily_cost(days=2)
    assert list(daily["daily"]) == ["2026-12-21", "2026-12-20"]
    assert daily["daily"]["2026-12-21"]["ai_provider"] == 0.24
    manager.create_budget(name="b1", amount=100.0)
    with pytest.raises(ValueError, match="already exists"):
        manager.create_budget(name="b1", amount=1.0)
    manager.add_budget_alert(
        budget_name="b1", alert_name="warn", threshold_pct=80.0)
    assert manager.list_budgets()["budgets"][0]["pct_used"] == 0.0
    assert manager.list_alerts()["total"] == 1
    with pytest.raises(ValueError, match="not found"):
        manager.add_budget_alert(
            budget_name="nope", alert_name="x", threshold_pct=1.0)


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.CostCliContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    manager = _manager()
    with pytest.raises(contract.CostCliContractError):
        manager.get_overview()
    with pytest.raises(contract.CostCliContractError):
        manager.create_budget(name="b", amount=1.0)
