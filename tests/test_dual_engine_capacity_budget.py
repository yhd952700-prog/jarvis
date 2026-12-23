"""Capacity-budget judgement sole authority is the TS
core (dual207 A): src/common/capacity_budget.py judges
through sidecar/src/capacity-budget-judgement.ts via
the resident test transport injected in conftest; only
typed facts (phase, numeric kind/class and exact
rational value, probe-error source, breach/warning
counts) cross IPC -- metric names never do -- and a
core outage fails closed. Name sorting stays local.
"""
from __future__ import annotations

import pytest

import src.dual_engine.capacity_budget_judgement as contract
from src.common.capacity_budget import assess_capacity


def test_block_throttle_allow_and_skip():
    out = assess_capacity(
        usage={"cpu": 101, "mem": 95, "disk": 10},
        budgets={"cpu": 100, "mem": 100, "disk": 100,
                 "net": 100})
    assert out == {"decision": "block", "breaches": ["cpu"],
                   "warnings": ["mem"]}
    out = assess_capacity(usage={"mem": 90},
                          budgets={"mem": 100})
    assert out == {"decision": "throttle", "breaches": [],
                   "warnings": ["mem"]}
    # Uncollected usage (missing or None) is skipped,
    # never counted as passing or breaching.
    out = assess_capacity(usage={"cpu": None},
                          budgets={"cpu": 100, "mem": 100})
    assert out == {"decision": "allow", "breaches": [],
                   "warnings": []}
    assert assess_capacity(usage={}, budgets={}) == {
        "decision": "allow", "breaches": [], "warnings": []}


def test_refusals_verbatim_and_quirks():
    with pytest.raises(
            ValueError,
            match="budget cpu must be positive number"):
        assess_capacity(usage={}, budgets={"cpu": 0})
    with pytest.raises(
            ValueError,
            match="budget cpu must be positive number"):
        assess_capacity(usage={}, budgets={"cpu": True})
    with pytest.raises(
            ValueError, match="usage cpu must be number >= 0"):
        assess_capacity(usage={"cpu": -1},
                        budgets={"cpu": 100})
    with pytest.raises(
            ValueError, match="usage cpu must be number >= 0"):
        assess_capacity(usage={"cpu": "many"},
                        budgets={"cpu": 100})
    # NaN budget passes the legacy <= 0 gate and never
    # breaches or warns; NaN usage likewise.
    out = assess_capacity(usage={"cpu": 10**9},
                          budgets={"cpu": float("nan")})
    assert out["decision"] == "allow"
    out = assess_capacity(usage={"cpu": float("nan")},
                          budgets={"cpu": 100})
    assert out["decision"] == "allow"
    # Huge int budget: legacy budget * 0.9 overflows
    # when usage does not breach first.
    with pytest.raises(OverflowError):
        assess_capacity(usage={"cpu": 1},
                        budgets={"cpu": 10**400})


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        assess_capacity(usage={"cpu": 1},
                        budgets={"cpu": 100})
