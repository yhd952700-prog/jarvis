"""Cost-check-j residual shapes (2026-12-28)."""
from enum import Enum

from src.common.cost_value import (
    cost_anomaly_verdict_or_none, cost_cli_budget_view_or_none,
    cost_label_or_none, cost_metadata_or_empty,
    cost_provider_or_none)


class _P(Enum):
    OPENAI = "openai"


def test_entity_injection_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob",
                "alice#bob", "openai&ampx", "openai;evil"):
        assert cost_label_or_none(bad, 128) is None, bad
    assert cost_provider_or_none("openai;evil", _P) is None
    for good in ("llama3:8b", "gpt-4.1-mini",
                 "meta-llama/Llama-3", "AT&T", "café",
                 "100% coverage", "my policy"):
        assert cost_label_or_none(good, 128) == good, good


def test_metadata_garbage_prefix_unsafe_int_filler():
    big = {f"api_key_{i}": "x" for i in range(1500)}
    big["real"] = "keep"
    out = cost_metadata_or_empty(big)
    assert out.get("real") == "keep"
    out = cost_metadata_or_empty(
        {"big": 9007199254740993, "safe": 42,
         "filler": "ㅤ", "note": "ok"})
    assert "big" not in out and "filler" not in out
    assert out["safe"] == 42 and out["note"] == "ok"


def test_anomaly_garbage_prefix_bots():
    bots = [{"junk": 1}] * 10001 + [
        {"index": 1, "tier": "anomaly",
         "median_daily_cost": 5, "mean_daily_cost": 1}]
    verdict = cost_anomaly_verdict_or_none(
        {"tier": "ready", "bots": bots})
    assert verdict is not None
    assert verdict["bots"][1]["tier"] == "anomaly"


def test_cli_alerts_garbage_prefix():
    class A:
        pass

    class B:
        pass

    alerts = []
    for i in range(1001):
        a = A()
        a.name, a.threshold_pct = f"junk{i}", -1
        a.triggered, a.triggered_at = False, None
        alerts.append(a)
    a = A()
    a.name, a.threshold_pct = "real", 80
    a.triggered, a.triggered_at = True, None
    alerts.append(a)
    b = B()
    b.name, b.amount, b.spent = "b", 10, 1
    b.period, b.category = "daily", None
    b.created_at, b.alerts = "2026-12-01T00:00:00", alerts
    view = cost_cli_budget_view_or_none(b)
    assert view is not None
    assert [x["name"] for x in view["alerts"]] == ["real"]
