"""Dual-engine sizing estimate core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.sizing_estimate import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.sizing_estimate as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_estimate_judgement_via_ts_core(ts_core):
    from src.benchmarks.sizing import estimate_sizing

    r = estimate_sizing(1_000_000, 365, 512, 5000)
    assert r["total_events"] == 1_000_000 * 365
    assert r["storage_bytes_with_overhead"] == r["storage_bytes"] * 2.0
    assert r["single_writer_bottleneck"] is False
    over = estimate_sizing(300_000_000, 30, 512, 5000)
    assert over["single_writer_bottleneck"] is True


def test_refusal_keeps_value_error_contract(ts_core):
    from src.benchmarks.sizing import estimate_sizing

    with pytest.raises(ValueError, match="must be > 0"):
        estimate_sizing(0, 365, 512, 5000)
    with pytest.raises(ValueError, match="ceiling_events_per_sec"):
        estimate_sizing(1000, 365, 512, 0)


def test_only_numeric_facts_cross_ipc(monkeypatch):
    import src.dual_engine.sizing_estimate as contract
    from src.benchmarks.sizing import estimate_sizing

    seen = {}

    def transport(request):
        seen.update(request)
        return {"ok": True, "result": {
            "total_events": 1, "storage_bytes": 2,
            "storage_bytes_with_overhead": 4,
            "sustained_events_per_sec": 0.5,
            "usable_ceiling_events_per_sec": 10,
            "single_writer_bottleneck": False}}

    client = contract.SizingEstimateClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    estimate_sizing(1000, 30, 512, 5000)
    assert seen["space_id"] == "global_legacy"
    assert set(seen["params"]) == {
        "events_per_day", "retention_days", "avg_event_bytes",
        "ceiling_events_per_sec", "safety_margin"}


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.sizing_estimate import (
        GLOBAL_SPACE,
        SizingEstimateRefusalError,
    )

    with pytest.raises(SizingEstimateRefusalError):
        ts_core.call("estimate", GLOBAL_SPACE, {
            "sizing_estimate_space_id": "space-other",
            "events_per_day": 1000, "retention_days": 30,
            "avg_event_bytes": 512, "ceiling_events_per_sec": 5000,
            "safety_margin": 0.5,
        })


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.sizing_estimate as contract
    from src.benchmarks.sizing import estimate_sizing

    def transport(request):
        raise RuntimeError("sidecar down")

    client = contract.SizingEstimateClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(contract.SidecarUnavailableError):
        estimate_sizing(1000, 30, 512, 5000)
