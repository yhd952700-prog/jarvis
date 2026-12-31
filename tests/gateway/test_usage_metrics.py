"""经营指标口径复算（数据分析预测模拟线）回归。

覆盖：5 指标手算对账（完成率/周期、日周月花费、模型占比、
员工负载、异常阈值）、未定价不按 0、任务维度聚合、预测样本
不足诚实态与区间、方案真数据默认值、方案同 seed 可复现、
/v1/usage/metrics Space 非成员中性 404。
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.common.metrics_registry import (
    METRIC_DEFINITIONS,
    compute_metrics,
    forecast_presentation,
    scenario_defaults,
)
from src.common.scenario_sim import ScenarioOption, simulate_scenarios
from src.gateway import account_usage, task_ledger
from src.gateway.ai_management import GoalViewer
from src.gateway.usage_summary import build_router

DAY = 86400.0
from datetime import datetime, timezone

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp()


def _task(status, assignee="bot-a", space="space-1", cycle_h=None):
    return {
        "status": status,
        "assignee": {"type": "bot", "id": assignee, "name": assignee},
        "space_id": space,
        "created_at_epoch": T0,
        "completed_at_epoch": (T0 + cycle_h * 3600.0) if cycle_h is not None else None,
    }


def _tasks():
    return [
        _task("completed", cycle_h=24),
        _task("completed", cycle_h=48),
        _task("completed", assignee="bot-b", cycle_h=72),
        _task("completed", assignee="bot-b", space=None, cycle_h=None),  # 缺完成时间剔除
        _task("failed"),
        _task("cancelled", assignee="bot-b"),
        _task("running"),
        _task("pending", assignee=""),
    ]


def _events():
    rows = []
    # 8 个有量日：前 7 日已知费用 1.0，第 8 日 10.0（异常日）
    for i in range(8):
        rows.append({
            "created_at": f"2026-12-{10 + i:02d}T10:00:00+00:00",
            "model": "priced-model", "cost": 1.0 if i < 7 else 10.0,
            "tokens_in": 100, "tokens_out": 10,
            "actor": "bot-a", "session_id": "sess",
        })
    rows.append({  # 未定价行：绝不按 0
        "created_at": "2026-12-10T11:00:00+00:00",
        "model": "unpriced-model", "cost": None,
        "tokens_in": 50, "tokens_out": 5,
        "actor": "bot-b", "session_id": "workbench-bot-b",
    })
    return rows


def test_definitions_registered_with_caliber():
    ids = [d["id"] for d in METRIC_DEFINITIONS]
    assert ids == ["task_completion", "usage_spend", "model_cost_share",
                   "employee_load", "anomaly_thresholds", "task_dimensions"]
    for definition in METRIC_DEFINITIONS:
        assert definition["source"] and definition["filter"]
        assert definition["unpriced"] and definition["formula"]


def test_five_metrics_reconcile_by_hand():
    result = compute_metrics(_tasks(), _events(),
                             forecaster=lambda v, steps=1: SimpleNamespace(
                                 projected=[1.0] * steps, historical_avg=1.0,
                                 trend="stable", confidence=0.5,
                                 basis_points=len(v), slope=0.0))
    completion = result["task_completion"]
    assert completion["total"] == 8
    assert completion["completed"] == 4 and completion["terminal"] == 6
    assert completion["completion_rate_terminal"] == round(4 / 6, 4)
    assert completion["cycle"]["sample"] == 3
    assert completion["cycle"]["excluded_no_time"] == 1
    assert completion["cycle"]["p50_hours"] == 48.0
    assert completion["cycle"]["p90_hours"] == pytest.approx(67.2)

    spend = result["usage_spend"]
    assert spend["total"]["cost_known_part"] == 17.0
    assert spend["total"]["cost"] is None  # 有未定价行，绝不按 0 充数
    assert spend["total"]["cost_complete"] is False
    assert spend["total"]["unpriced_rows"] == 1
    assert len(spend["daily"]) == 8 and len(spend["monthly"]) == 1
    assert spend["monthly"][0]["month"] == "2026-12"
    assert spend["weekly"]  # ISO 周桶在位
    day10 = spend["daily"][0]
    assert day10["cost_known_part"] == 1.0 and day10["unpriced_rows"] == 1

    share = {row["model"]: row for row in result["model_cost_share"]}
    assert share["priced-model"]["share_pct"] == 100.0
    assert share["unpriced-model"]["share_pct"] is None
    assert share["unpriced-model"]["pricing_status"] == "unknown_price"

    load = {row["assignee_id"]: row for row in result["employee_load"]}
    assert load["bot-a"]["completed"] == 2 and load["bot-a"]["running"] == 1
    assert load["bot-a"]["open"] == 1 and load["bot-a"]["failed"] == 1
    assert load["bot-b"]["usage_unpriced_rows"] == 1
    assert load["unassigned"]["open"] == 1

    anomalies = result["anomalies"]
    # 日费用 [1]*7+[10]：p90=3.7，2*p50=2，阈值 3.7，只标第 8 日
    assert anomalies["daily_cost"]["status"] == "ok"
    assert anomalies["daily_cost"]["flagged_dates"] == ["2026-12-17"]
    assert anomalies["cycle"]["over_p90_count"] == 1  # 72h > p90 67.2

    dims = result["task_dimensions"]
    assert dims["status_distribution"]["completed"] == 4
    by_space = {row["space_id"]: row for row in dims["by_space"]}
    assert by_space["space-1"]["total"] == 7
    assert by_space["no_space"]["total"] == 1
    by_bot = {row["assignee_id"]: row for row in dims["by_assignee"]}
    assert by_bot["bot-b"]["completion_rate_terminal"] == round(2 / 3, 4)


def test_forecast_insufficient_sample_is_honest():
    out = forecast_presentation([1.0, 2.0], steps=7, label="日费用")
    assert out["status"] == "insufficient_sample"
    assert out["projected"] is None and out["interval"] is None
    assert out["sample"] == 2 and out["required_sample"] == 4


def test_forecast_interval_wraps_projection():
    def fake(values, steps=1):
        return SimpleNamespace(projected=[10.0] * steps,
                               historical_avg=sum(values) / len(values),
                               trend="stable", confidence=0.8,
                               basis_points=len(values), slope=0.0)

    out = forecast_presentation([8.0, 12.0, 9.0, 11.0, 10.0], steps=3,
                                forecaster=fake)
    assert out["status"] == "ok" and len(out["interval"]) == 3
    for point in out["interval"]:
        assert point["low"] <= point["projected"] <= point["high"]
        assert point["low"] >= 0
    # 区间随步数展宽（不确定度如实呈现）
    widths = [p["high"] - p["low"] for p in out["interval"]]
    assert widths[0] < widths[-1]


def test_forecast_core_unavailable_is_honest():
    def boom(values, steps=1):
        raise RuntimeError("sidecar down")

    out = forecast_presentation([1.0, 2.0, 3.0, 4.0], forecaster=boom)
    assert out["status"] == "unavailable" and out["projected"] is None


def test_scenario_defaults_from_real_ledger_rows():
    out = scenario_defaults(_tasks(), _events())
    defaults = out["defaults"]
    assert defaults["unit_cost"] == round(17.0 / 4, 6)  # 已知费用/已完成
    assert defaults["lead_days"] == 2.0  # p50 48h
    assert defaults["defect_rate"] == round(1 / 5, 4)
    assert defaults["volatility"] is not None
    assert out["assumptions"] and "不自动执行" in out["note"]
    empty = scenario_defaults([], [])
    assert empty["defaults"]["unit_cost"] is None
    assert empty["defaults"]["lead_days"] is None


def test_scenario_same_seed_reproducible_with_defaults():
    defaults = scenario_defaults(_tasks(), _events())["defaults"]
    options = [
        ScenarioOption(name="按历史", unit_cost=defaults["unit_cost"],
                       lead_days=defaults["lead_days"],
                       lead_std_days=defaults["lead_std_days"],
                       defect_rate=defaults["defect_rate"],
                       volatility=defaults["volatility"]),
        ScenarioOption(name="手填", unit_cost=3.0, lead_days=1.0),
    ]
    first = simulate_scenarios(options, trials=2000, seed=7, deadline_days=3)
    second = simulate_scenarios(options, trials=2000, seed=7, deadline_days=3)
    assert first == second


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    account_usage._initialised.clear()
    yield
    account_usage._initialised.clear()


def _client(viewer):
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer))
    return TestClient(app)


def test_metrics_endpoint_and_space_negative(usage_db, monkeypatch):
    fake_ledger = SimpleNamespace(list_tasks=lambda **kw: {
        "total": len(_tasks()), "limit": kw["limit"],
        "offset": kw["offset"], "items": _tasks()})
    monkeypatch.setattr(task_ledger, "get_task_ledger", lambda *a, **k: fake_ledger)
    member = GoalViewer(principal="child_a", subtree=("child_a",), is_root=False)
    client = _client(member)
    ok = client.get("/v1/usage/metrics", params={"days": 3650 // 10})
    assert ok.status_code == 200
    body = ok.json()
    assert body["status"] == "ok" and body["definitions"]
    assert "task_dimensions" in body and "scenario_defaults" in body
    # 非成员/不存在 Space：中性 404，不泄露存在性
    denied = client.get("/v1/usage/metrics",
                        params={"space_id": "no-such-space"})
    assert denied.status_code == 404
