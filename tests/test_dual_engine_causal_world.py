"""Causal-world judgement sole authority is the TS
core (dual211 A): src/intelligence/causal_world.py
judges through sidecar/src/causal-world-judgement.ts
via the resident test transport injected in
conftest; only typed facts (node/key indices, probe
outcomes, exact float bit patterns) cross IPC --
edge names, state keys and values' text never do --
and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.causal_world_judgement as contract
from src.intelligence._common import IntelError
from src.intelligence.causal_world import causal_check, state_sandbox


def test_causal_identifiable():
    result = causal_check(
        "sp1", edges=[["a", "b"], ["c", "b"]],
        treatment="a", outcome="b",
        confounders_declared=True, sample_count=30,
        refutation_done=True)
    assert result == {
        "space_id": "sp1", "identifiable": True,
        "reasons": [], "effect_estimate": None,
        "needs_symbolic_library": True,
        "library_trigger": "DoWhy (MIT) isolated analysis POC",
    }


def test_causal_reasons_in_legacy_order():
    result = causal_check(
        "sp1", edges=[["a", "b"], ["b", "a"]],
        treatment="a", outcome="b",
        confounders_declared=False, sample_count=29,
        refutation_done=False)
    assert result["identifiable"] is False
    assert result["reasons"] == [
        "graph_has_cycle", "insufficient_samples",
        "confounders_not_declared", "refutation_not_done",
    ]


def test_causal_shape_errors():
    with pytest.raises(IntelError, match="edges must be a list"):
        causal_check("sp1", edges={}, treatment="a",
                     outcome="b", confounders_declared=True,
                     sample_count=30, refutation_done=True)
    with pytest.raises(
            IntelError, match="treatment/outcome must appear"):
        causal_check("sp1", edges=[["a", "b"]],
                     treatment="z", outcome="b",
                     confounders_declared=True,
                     sample_count=30, refutation_done=True)


def test_sandbox_trace_and_guard():
    result = state_sandbox(
        "sp1", initial={"cash": 10, "debt": 3},
        transitions=[{"deltas": {"cash": -4}},
                     {"deltas": {"cash": 1.5, "debt": -3}}],
        nonnegative_keys=["cash"])
    assert result["kind"] == "deterministic_sandbox"
    assert result["is_world_model"] is False
    assert result["final"] == {"cash": 7.5, "debt": 0.0}
    assert result["trace"] == [
        {"cash": 10.0, "debt": 3.0},
        {"cash": 6.0, "debt": 3.0},
        {"cash": 7.5, "debt": 0.0},
    ]
    with pytest.raises(IntelError, match="would go negative"):
        state_sandbox(
            "sp1", initial={"cash": 1},
            transitions=[{"deltas": {"cash": -2}}],
            nonnegative_keys=["cash"])


def test_core_outage_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        causal_check("sp1", edges=[["a", "b"]],
                     treatment="a", outcome="b",
                     confounders_declared=True,
                     sample_count=30, refutation_done=True)
