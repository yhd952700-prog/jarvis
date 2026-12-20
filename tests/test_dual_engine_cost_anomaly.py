"""Dual-engine cost anomaly core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.cost_anomaly import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.cost_anomaly as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _rows(bot, daily_costs):
    return [
        {"actor": bot, "created_at": f"2026-12-{i + 1:02d}T00:00:00",
         "cost": cost}
        for i, cost in enumerate(daily_costs)
    ]


def test_scan_judgement_via_ts_core(ts_core):
    from src.ai.cost_anomaly import scan_cost_anomaly

    rows = _rows("bot-secret-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0])
    rows.append({"actor": "bot-secret-a",
                 "created_at": "2026-12-07T01:00:00", "cost": None})
    report = scan_cost_anomaly(rows)
    assert report["tier"] == "degraded"
    assert [a["bot_id"] for a in report["anomalies"]] == ["bot-secret-a"]
    assert report["bots"][0]["median_daily_cost"] == 1.0
    assert report["unknown_price_rows"] == 1


def test_bot_identity_never_crosses_ipc(monkeypatch):
    import src.dual_engine.cost_anomaly as contract
    from src.ai.cost_anomaly import scan_cost_anomaly

    seen = {}

    def transport(request):
        seen.update(request)
        return {"ok": True, "result": {
            "tier": "ready",
            "bots": [{"index": 0, "tier": "normal",
                      "median_daily_cost": 1.0, "mean_daily_cost": 1.0}],
            "anomalies": []}}

    client = contract.CostAnomalyClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    scan_cost_anomaly(_rows("bot-secret-a", [1.0] * 6))
    blob = repr(seen)
    assert "bot-secret-a" not in blob
    assert "2026-12" not in blob
    assert seen["space_id"] == "global_legacy"
    assert seen["params"]["bots"][0]["index"] == 0


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.cost_anomaly import (
        GLOBAL_SPACE,
        CostAnomalyRefusalError,
    )

    with pytest.raises(CostAnomalyRefusalError):
        ts_core.call("scan", GLOBAL_SPACE, {
            "space_id": GLOBAL_SPACE,
            "cost_anomaly_space_id": "space-other",
            "min_days": 5, "threshold": 2.0,
            "known_rows": 0, "unknown_rows": 0, "bots": [],
        })


def test_core_unavailable_fails_closed_no_pause(monkeypatch):
    import src.dual_engine.cost_anomaly as contract
    from src.ai.cost_anomaly import scan_and_pause

    def transport(request):
        raise RuntimeError("sidecar down")

    client = contract.CostAnomalyClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    paused = []
    with pytest.raises(contract.SidecarUnavailableError):
        scan_and_pause(
            _rows("bot-a", [1.0, 1.1, 0.9, 1.0, 1.05, 1.0, 40.0]),
            control_fn=lambda *a, **k: paused.append(a) or {"paused": True})
    assert paused == []
