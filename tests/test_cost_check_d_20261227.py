"""Cost check d guards: CLI budget/alert residual shapes."""
import math

import pytest

from src.cli.cost_commands import BudgetAlert, CliBudget, CostReportManager


def test_cli_budget_rejects_negative_and_junk():
    for kwargs in (
        dict(name="a", amount=-5, period="monthly"),
        dict(name="a", amount=5, period="monthly", spent=-99),
        dict(name="a", amount=5, period="yearly"),
        dict(name="x" * 100000, amount=5, period="monthly"),
        dict(name="a", amount=5, period="monthly", created_at="junk"),
        dict(name="a", amount="5", period="monthly"),
        dict(name="a", amount=10**400, period="monthly"),
    ):
        with pytest.raises(ValueError):
            CliBudget(**kwargs)
    ok = CliBudget(name="a", amount=0, period=" Daily ", spent=1)
    assert ok.period == "daily" and ok.amount == 0


def test_cli_alert_rejects_bad_threshold_and_stamp():
    for kwargs in (
        dict(name="a", threshold_pct=-50),
        dict(name="a", threshold_pct=10000),
        dict(name="a", threshold_pct="80"),
        dict(name="a", threshold_pct=80, triggered_at="junk"),
        dict(name="x" * 100000, threshold_pct=80),
    ):
        with pytest.raises(ValueError):
            BudgetAlert(**kwargs)
    assert BudgetAlert(name="a", threshold_pct=100).threshold_pct == 100


def test_create_and_alert_zero_write_on_junk():
    m = CostReportManager()
    with pytest.raises(ValueError):
        m.create_budget(name="neg", amount=-100)
    with pytest.raises(ValueError):
        m.create_budget(name="jp", amount=10, period="yearly")
    assert m._budgets == {}
    m.create_budget(name="b", amount=100)
    with pytest.raises(ValueError):
        m.add_budget_alert("b", "a1", -50)
    assert m._budgets["b"].alerts == []
    out = m.add_budget_alert("b", "a1", 80)
    assert out["threshold_pct"] == 80.0


def test_tampered_budget_rows_skip_not_crash():
    m = CostReportManager()
    good = CliBudget(name="good", amount=100, period="monthly", spent=10)
    good.alerts.append(BudgetAlert(name="warn", threshold_pct=80))
    bad = CliBudget(name="bad", amount=100, period="monthly")
    bad.amount = math.nan
    bad.alerts = "abc"
    m._budgets = {"good": good, "bad": bad, "junk": {"api_key": "SECRET"}}
    listed = m.list_budgets()["budgets"]
    assert [b["name"] for b in listed] == ["good"]
    assert "SECRET" not in repr(listed)
    alerts = m.list_alerts()
    assert alerts["total"] == 1
    assert alerts["alerts"][0]["alert"] == "warn"


def test_tampered_alert_rows_skip_not_crash():
    m = CostReportManager()
    b = CliBudget(name="b", amount=100, period="monthly")
    a = BudgetAlert(name="warn", threshold_pct=80)
    a.threshold_pct = math.inf
    b.alerts = [a, "junk", BudgetAlert(name="ok", threshold_pct=50)]
    m._budgets = {"b": b}
    assert [x["name"] for x in m.list_budgets()["budgets"][0]["alerts"]] == ["ok"]
    assert [x["alert"] for x in m.list_alerts()["alerts"]] == ["ok"]
