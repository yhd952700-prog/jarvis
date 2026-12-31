"""Absolute floor + calendar zero-fill (2026-12-26 small items)."""
from src.ai.cost_anomaly import scan_cost_anomaly


def _row(day, cost, bot="b1"):
    return {"actor": bot, "created_at": f"2026-12-{day:02d}T00:00:00", "cost": cost}


def test_micro_spike_below_floor_not_anomaly():
    rows = [_row(d, 0.01) for d in range(1, 8)] + [_row(8, 0.5)]
    report = scan_cost_anomaly(rows)
    assert report["anomalies"] == []


def test_calendar_zero_fill_dormancy_then_spike():
    rows = [_row(1, 1.0), _row(20, 40.0)]
    report = scan_cost_anomaly(rows)
    assert report["bots"][0]["days"] == 20
    assert [a["bot_id"] for a in report["anomalies"]] == ["b1"]
