"""Bounded cost-anomaly series (2026-12-26 usage-cost-next).

Zero-fill span was unbounded: one corrupt far-future/far-past
ledger date inflated the daily series to millions of zeros
(IPC/memory blow-up, scan protection dead) and a future-dated
spike posed as the judged last day.
"""
import datetime

from src.ai.cost_anomaly import MAX_SERIES_DAYS, scan_cost_anomaly

TODAY = datetime.date(2026, 12, 26)


def _row(day, cost, bot="b1"):
    return {"actor": bot, "created_at": f"{day}T00:00:00", "cost": cost}


def test_future_dated_spike_is_corrupt_not_last_day():
    rows = [_row(f"2026-12-{d:02d}", 1.0) for d in range(1, 8)]
    rows.append(_row("9999-12-31", 10000.0))
    report = scan_cost_anomaly(rows, today=TODAY)
    assert report["anomalies"] == []
    assert report["unattributed_rows"] == 1
    assert report["tier"] != "ready"
    assert report["bots"][0]["days"] == 7


def test_ancient_row_windows_series_and_degrades():
    rows = [_row("0001-01-01", 1.0)]
    rows += [_row(f"2026-12-{d:02d}", 1.0) for d in range(1, 8)]
    report = scan_cost_anomaly(rows, today=TODAY)
    assert report["bots"][0]["days"] == MAX_SERIES_DAYS
    assert report["series_windowed_bots"] == 1
    assert report["rows_truncated"] is True
    assert report["tier"] != "ready"
