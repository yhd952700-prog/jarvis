"""Dual-engine ops token report core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil
from datetime import date

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.ops_token_report import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route ops report adapter calls to the one-shot TS core."""
    import src.dual_engine.ops_token_report as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


ROWS = [
    {"actor": "bot-b", "model": "m1", "created_at": "2026-12-14",
     "total_tokens": 21000, "cost": 1.0, "estimated": True},
    {"actor": "bot-b", "model": "m1", "created_at": "2026-12-15",
     "total_tokens": 21000, "cost": 1.0, "estimated": True},
    {"actor": "bot-b", "model": "m2", "created_at": "2026-12-16",
     "total_tokens": 21000, "cost": None, "estimated": True},
    {"actor": "bot-a", "model": "m1", "created_at": "2026-12-16",
     "tokens_in": 60, "tokens_out": 40, "cost": 0.5},
    {"actor": "bot-a", "model": "m1", "created_at": "2026-12-01",
     "total_tokens": 999, "cost": 9.0},
]


def test_unit_cost_and_ranking(ts_core):
    from src.ai.ops_console import bot_ranking, unit_cost_view

    unit = unit_cost_view(usage_rows=ROWS)
    assert [i["bot_id"] for i in unit["items"]] == ["bot-a", "bot-b"]
    assert unit["items"][0]["total_tokens"] == 1099
    # Unknown price is never reported as 0.
    assert unit["items"][1]["cost"] is None
    assert unit["items"][1]["cost_complete"] is False
    rank = bot_ranking(usage_rows=ROWS)
    assert rank["ranking"][0]["bot_id"] == "bot-a"
    assert rank["suggestions"][0]["bot_id"] == "bot-b"
    assert rank["automatic_action_taken"] is False


def test_weekly_report(ts_core):
    from src.ai.ops_console import weekly_token_report

    out = weekly_token_report(usage_rows=ROWS, week_end=date(2026, 12, 16))
    assert out["week_start"] == "2026-12-10"
    assert out["total_tokens"] == 63100
    assert out["by_model"][0] == {
        "name": "m1", "calls": 3, "total_tokens": 42100}
    points = [p["point"] for p in out["waste_points"]]
    assert points == ["estimated_usage_share_high", "high_tokens_per_call"]
    assert out["waste_points"][1]["bot_id"] == "bot-b"


def test_invalid_facts_fail_closed(ts_core):
    from src.ai.ops_console import unit_cost_view
    from src.dual_engine.ops_token_report import OpsTokenReportRefusalError

    with pytest.raises(OpsTokenReportRefusalError):
        unit_cost_view(usage_rows=[{"actor": "b", "total_tokens": "12"}])
    with pytest.raises(OpsTokenReportRefusalError):
        unit_cost_view(usage_rows=[{"actor": "b", "cost": float("nan")}])


def test_python_judgement_deleted():
    text = (ROOT / "src/ai/ops_console.py").read_text(encoding="utf-8")
    assert "ops-token-report.ts" in text
    assert "> 20000" not in text
    assert "estimated_usage_share_high" not in text
