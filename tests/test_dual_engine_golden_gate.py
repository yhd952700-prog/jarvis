"""Dual-engine golden gate core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.golden_gate import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.golden_gate as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_normalize_through_ts_core_keeps_old_decisions(ts_core):
    from src.evaluation.golden_gate import normalize_status

    assert normalize_status(True).state == "passed"
    assert normalize_status(False).state == "blocked"
    assert normalize_status({}).allowed is False
    d = normalize_status({"baseline_score": None, "blocked": True,
                          "reasons": ["no_baseline"]})
    assert d.allowed is True
    assert d.state == "no_baseline"
    d = normalize_status({"baseline_score": 0.8, "last_score": 0.4,
                          "blocked": True, "last_run_at": 1.0,
                          "reasons": ["regression: score 0.4000 < baseline 0.8000"]})
    assert d.allowed is False
    assert "regression" in d.reason
    d = normalize_status({"baseline_score": 0.8, "last_score": 0.85,
                          "blocked": False, "last_run_at": 1.0, "reasons": []})
    assert d.allowed is True
    assert d.state == "passed"
    d = normalize_status({"baseline_set": True, "blocked": False,
                          "last_run": None})
    assert d.allowed is False
    assert d.state == "blocked"
    assert "无最近通过运行" in d.reason


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.golden_gate as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.evaluation.golden_gate import normalize_status

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    d = normalize_status({"baseline_set": True, "blocked": False,
                          "last_run": {"passed": True}})
    assert d.allowed is False
    assert d.state == "unknown"
    assert "fail-closed" in d.reason


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.golden_gate import (
        GLOBAL_SPACE,
        GoldenGateRefusalError,
    )

    with pytest.raises(GoldenGateRefusalError) as caught:
        ts_core.call("normalize", GLOBAL_SPACE, {
            "golden_gate_space_id": "other-space",
        })
    assert caught.value.reason == "space_mismatch"
