"""Dual-engine 110A: usage spend TS sole authority."""
from __future__ import annotations

import pytest


def _events():
    return [
        {"created_at": "2026-12-21T10:00:00", "model": "m-a",
         "cost": 1.5, "tokens_in": 10, "tokens_out": 5,
         "actor": "bot-a"},
        {"created_at": "2026-12-22T10:00:00", "model": "m-b",
         "cost": None, "tokens_in": 3, "tokens_out": 2,
         "actor": "bot-b"},
        {"created_at": "not-a-date", "model": "m-a",
         "cost": 2.5, "tokens_in": 1, "tokens_out": 1,
         "actor": "bot-a"},
    ]


def test_spend_buckets_and_unpriced():
    from src.common.metrics_registry import _usage_spend

    out = _usage_spend(_events())
    assert [d["date"] for d in out["daily"]] == [
        "2026-12-21", "2026-12-22"]
    assert out["daily"][0]["cost"] == 1.5
    assert out["daily"][1]["cost"] is None
    assert out["daily"][1]["cost_complete"] is False
    assert out["rows_without_date"] == 1
    assert out["total"]["calls"] == 3
    assert out["total"]["cost_known_part"] == 4.0
    assert out["total"]["unpriced_rows"] == 1


def test_model_share_unknown_price():
    from src.common.metrics_registry import _model_share

    out = _model_share(_events())
    by_model = {row["model"]: row for row in out}
    assert by_model["m-a"]["share_pct"] == 100.0
    assert by_model["m-a"]["pricing_status"] == "priced"
    assert by_model["m-b"]["share_pct"] is None
    assert by_model["m-b"]["pricing_status"] == "unknown_price"
    assert out[0]["model"] == "m-a"


def test_employee_load_rollup():
    from src.common.metrics_registry import _employee_load

    tasks = [
        {"status": "running", "assignee": {"id": "bot-a"}},
        {"status": "completed", "assignee": {"id": "bot-b"}},
        {"status": "pending"},
    ]
    out = _employee_load(tasks, _events())
    by_id = {row["assignee_id"]: row for row in out}
    assert by_id["bot-a"]["open"] == 1
    assert by_id["bot-a"]["usage_calls"] == 2
    assert by_id["bot-a"]["usage_cost_known_part"] == 4.0
    assert by_id["bot-b"]["completed"] == 1
    assert by_id["bot-b"]["usage_unpriced_rows"] == 1
    assert by_id["unassigned"]["open"] == 1
    assert out[0]["open"] == 1


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.usage_spend as contract
    from src.common.metrics_registry import _usage_spend

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        _usage_spend(_events())
