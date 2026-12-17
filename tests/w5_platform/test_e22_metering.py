"""E22 成本代码侧：mock 标 mock、未知价 null、超限熔断实测一次。"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.cost import metering


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    monkeypatch.delenv(metering.MOCK_ENV, raising=False)
    from src.gateway.cost_metering_api import router

    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_mock_default_off_and_labeled(client, monkeypatch):
    resp = client.post(
        "/v1/cost/metering/mock-usage",
        json={"bot_id": "bot-mock", "tokens_in": 100, "tokens_out": 50},
    )
    assert resp.status_code == 403  # 默认关，不许悄悄写 mock
    monkeypatch.setenv(metering.MOCK_ENV, "1")
    resp = client.post(
        "/v1/cost/metering/mock-usage",
        json={"bot_id": "bot-mock", "tokens_in": 100, "tokens_out": 50},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["mock"] is True and body["model"].startswith("mock:")
    status = client.get("/v1/cost/metering/status").json()
    assert status["mock_metering_enabled"] is True
    assert "待 Hughes 输入" in status["providers"]["claude"]


def test_savings_unknown_price_is_null_not_zero(client):
    body = client.post(
        "/v1/cost/metering/savings",
        json={
            "tokens_in": 1000,
            "tokens_out": 1000,
            "actual_model": "mock:mock-provider",
            "baseline_model": "no-such-model",
        },
    ).json()
    assert body["savings"] is None
    assert body["pricing_status"] == "unknown_price"
    assert "未知价" in body["message"]


def test_savings_priced_math():
    result = metering.savings_estimate(
        tokens_in=1000,
        tokens_out=1000,
        actual_model="cheap",
        baseline_model="pricey",
        price_table={"cheap": 0.001, "pricey": 0.01},
    )
    assert result["pricing_status"] == "priced"
    assert result["savings"] > 0
    assert result["actual_cost"] < result["baseline_cost"]


def test_cap_fuse_triggers_over_limit(tmp_path, monkeypatch):
    """超限熔断实测：已定价用量超过 Bot 月上限 → capped=True。"""
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a-state.json"))
    from src.gateway import a2a, account_usage

    monkeypatch.setattr(
        account_usage, "_price_table", lambda models: {"priced-model": 1.0}
    )
    account_usage.record_usage(
        actor="bot-fuse",
        key_owner="bot-fuse",
        model="priced-model",
        tokens_in=100_000,
        tokens_out=0,
        session_id="workbench-bot-fuse",
        correlation_id="e22-fuse-1",
    )
    a2a.set_monthly_cap("bot-fuse", 1.0)
    status = metering.cap_fuse_check("bot-fuse")
    assert status["cost"] is not None and status["cost"] >= 1.0
    assert status["capped"] is True  # 熔断触发
    a2a.set_monthly_cap("bot-fuse", 10_000.0)
    assert metering.cap_fuse_check("bot-fuse")["capped"] is False
