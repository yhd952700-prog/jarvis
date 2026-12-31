"""Dual-engine 105A: usage report assembly TS sole authority."""
from __future__ import annotations

import pytest


def _events():
    return [
        {"created_at": "2026-12-20T01:00:00", "model": "m1",
         "actor": "bot-a", "tokens_in": 100, "tokens_out": 50,
         "cost": 1.0},
        {"created_at": "2026-12-21T01:00:00", "model": "m2",
         "actor": "bot-b", "tokens_in": 200, "tokens_out": 100,
         "cost": 3.0},
        {"created_at": "2026-11-01T01:00:00", "model": "m1",
         "actor": "bot-a", "tokens_in": 10, "tokens_out": 5,
         "cost": None},
    ]


def test_report_through_ts_core():
    from src.dual_engine.usage_report import judge_report

    prev = [
        {"created_at": "2026-12-01T00:00:00", "model": "m1",
         "actor": "bot-a", "tokens_in": 10, "tokens_out": 10,
         "cost": 2.0},
        {"created_at": "2026-12-15T00:00:00", "model": "m1",
         "actor": "bot-a", "tokens_in": 1, "tokens_out": 1,
         "cost": 99.0},
    ]
    report = judge_report(_events(), prev,
                          since="2026-12-10T00:00:00", days=30)
    assert report["days"] == 30
    assert report["current"]["calls"] == 3
    assert report["current"]["total_tokens"] == 465
    assert report["current"]["cost_known_part"] == 4.0
    assert report["current"]["unknown_models"] == ["m1"]
    assert report["previous"]["calls"] == 1
    assert report["compare"] == {"calls_delta": 2,
                                  "tokens_delta": 445,
                                  "cost_known_delta": 2.0}
    assert [d["date"] for d in report["daily"]] == [
        "2026-11-01", "2026-12-20", "2026-12-21"]
    assert [m["month"] for m in report["monthly_billing"]] == [
        "2026-11", "2026-12"]
    assert report["forecast"]["daily_avg_cost_known"] == 1.333333
    assert report["allocation"]["by_bot"] == [
        {"bot_id": "bot-a", "cost_known_part": 1.0,
         "share_pct": 25.0},
        {"bot_id": "bot-b", "cost_known_part": 3.0,
         "share_pct": 75.0}]
    assert report["allocation"]["by_model"][1]["model"] == "m2"
    assert len(report["saving_tips"]) == 2
    assert "m1" in report["saving_tips"][0]
    assert "m2" in report["saving_tips"][1]
    assert report["free_quota"] is None


def test_empty_report_tip():
    from src.dual_engine.usage_report import judge_report

    report = judge_report([], [], since="2026-12-10", days=7)
    assert report["current"]["calls"] == 0
    assert report["forecast"]["next_30d_cost_known"] == 0.0
    assert len(report["saving_tips"]) == 1


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.usage_report as contract

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        contract.judge_report(_events(), [], since="x", days=30)
