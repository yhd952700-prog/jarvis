"""Dual-engine routing quality core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.routing_quality import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.routing_quality as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_record_and_status_through_ts_core(ts_core, tmp_path):
    from src.ai import routing_quality

    path = str(tmp_path / "quality.json")
    for _ in range(3):
        routing_quality.record_outcome("light", success=False, path=path)
    status = routing_quality.quality_status(path=path)
    assert status["judgement"]["verdict"] == "insufficient"
    assert status["light_allowed"] is True
    assert status["estimated_savings_usd"] is None
    assert status["light"] == {"successes": 0, "trials": 3, "escalated": 0}

    for _ in range(40):
        routing_quality.record_outcome(
            "light", success=True, estimated_savings_usd=0.001, path=path)
    status = routing_quality.quality_status(path=path)
    assert status["light_allowed"] is True
    assert status["estimated_savings_usd"] == pytest.approx(0.04)
    assert status["savings_known_turns"] == 40


def test_regressed_stops_downgrade_through_ts_core(ts_core, tmp_path):
    from src.ai import routing_quality

    path = str(tmp_path / "quality.json")
    for _ in range(30):
        routing_quality.record_outcome(
            "light", success=False, escalated=True, path=path)
    status = routing_quality.quality_status(path=path)
    assert status["judgement"]["verdict"] == "regressed"
    assert status["light_allowed"] is False
    assert routing_quality.light_allowed(path=path) is False
    assert status["light"]["escalated"] == 30


def test_corrupt_row_shapes_preserved(ts_core, tmp_path):
    from src.ai import routing_quality

    path = tmp_path / "quality.json"
    path.write_text(json.dumps({
        "light": {"successes": "2", "trials": 3.9, "extra": "kept"},
        "hard": {"successes": 1, "trials": 1, "escalated": 0},
        "estimated_savings_usd": "0.5",
        "savings_known_turns": 2,
        "updated_at": 10,
        "other_key": [1, 2],
    }), encoding="utf-8")
    state = routing_quality.record_outcome(
        "hard", success=True, path=str(path))
    # Untouched light row and extra keys survive verbatim.
    assert state["light"] == {"successes": "2", "trials": 3.9, "extra": "kept"}
    assert state["hard"]["trials"] == 2
    assert state["hard"]["successes"] == 2
    assert state["other_key"] == [1, 2]
    status = routing_quality.quality_status(path=str(path))
    assert status["judgement"]["successes"] == 2
    assert status["judgement"]["trials"] == 3
    assert status["estimated_savings_usd"] == 0.5


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.routing_quality import RoutingQualityRefusalError

    with pytest.raises(RoutingQualityRefusalError):
        ts_core.call("status", "global_legacy",
                     {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.routing_quality as contract
    from src.ai import routing_quality

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    path = str(tmp_path / "quality.json")
    with pytest.raises(RuntimeError):
        routing_quality.record_outcome("light", success=True, path=path)
    with pytest.raises(RuntimeError):
        routing_quality.quality_status(path=path)
    # Pre-existing chat contract: quality-ledger fault never blocks
    # chat and never fabricates a verdict.
    assert routing_quality.light_allowed(path=path) is True
