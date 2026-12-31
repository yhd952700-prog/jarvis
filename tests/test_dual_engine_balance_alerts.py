"""Dual-engine balance alerts core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.balance_alerts import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.balance_alerts as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_balance_alerts_judge_through_ts_core(ts_core, tmp_path):
    from src.ai import ops_console as ops

    store = ops.OpsStateStore(tmp_path / "ops.json")
    store.set_balance_config("openai", alert_ratio=0.8, spend_cap=100.0)
    view = ops.balance_alerts(
        store=store, spends={"openai": {"cost": 90.0, "cost_complete": True}})
    item = view["items"][0]
    assert item["provider"] == "openai"
    assert item["used_ratio"] == 0.9
    assert item["alert"] is True
    assert view["alerting"] == 1
    assert item["pricing_status"] == "priced"
    assert item["auto_recharge_executed"] is False


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.balance_alerts import BalanceAlertsRefusalError

    with pytest.raises(BalanceAlertsRefusalError):
        ts_core.call("judge", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.balance_alerts as contract
    from src.ai import ops_console as ops

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    store = ops.OpsStateStore(tmp_path / "ops.json")
    with pytest.raises(RuntimeError):
        ops.balance_alerts(store=store, spends={})
