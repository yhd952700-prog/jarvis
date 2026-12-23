"""Canary-gate judgement sole authority is the TS core
(dual206 A): src/common/canary_gate.py judges through
sidecar/src/canary-gate-judgement.ts via the resident
test transport injected in conftest; only typed facts
(phase, numeric kind/class and exact rational value,
probe-error source) cross IPC -- channel names never
do -- and a core outage fails closed. Channel
passthrough stays local.
"""
from __future__ import annotations

import pytest

import src.dual_engine.canary_gate_judgement as contract
from src.common.canary_gate import decide_canary


def _metrics(**over):
    base = {
        "rollout_pct": 10,
        "error_rate": 0.01,
        "max_error_rate": 0.05,
        "samples": 500,
        "min_samples": 100,
        "channel_from": "internal",
        "channel_to": "beta",
    }
    base.update(over)
    return base


def test_promote_hold_rollback():
    out = decide_canary(_metrics())
    assert out == {
        "decision": "promote",
        "reason": "gates passed",
        "channel_from": "internal",
        "channel_to": "beta",
        "rollout_pct": 10,
        "bypasses_release_gate": False,
    }
    assert decide_canary(_metrics(samples=50))["decision"] == "hold"
    assert decide_canary(
        _metrics(error_rate=0.5))["decision"] == "rollback"
    # Insufficient samples wins over error rate (legacy order).
    assert decide_canary(
        _metrics(samples=1, error_rate=0.5))["decision"] == "hold"


def test_refusals_verbatim():
    with pytest.raises(ValueError, match="rollout_pct must be 0..100"):
        decide_canary(_metrics(rollout_pct=101))
    with pytest.raises(ValueError, match="rollout_pct must be 0..100"):
        decide_canary(_metrics(rollout_pct=True))
    with pytest.raises(ValueError, match="error_rate must be number >= 0"):
        decide_canary(_metrics(error_rate=-1))
    with pytest.raises(
            ValueError, match="min_samples must be number >= 0"):
        decide_canary(_metrics(min_samples="many"))
    # NaN error rate passes the legacy >= 0 gate (nan < 0 is
    # False) and never exceeds the max: promote, verbatim.
    assert decide_canary(
        _metrics(error_rate=float("nan")))["decision"] == "promote"


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        decide_canary(_metrics())
