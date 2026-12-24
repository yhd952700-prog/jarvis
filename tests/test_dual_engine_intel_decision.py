"""Intel decision judgement sole authority is the TS core
(dual266 A): src/intelligence/decision.py judges through
sidecar/src/intel-decision-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.intel_decision_judgement as contract
from src.intelligence import decision
from src.intelligence._common import IntelError


def test_forecast_gate_and_score_options():
    low = decision.forecast_decision_gate(
        "s1", sample_count=3, forecast=None, action_kind="order")
    assert low["decision_ready"] is False
    assert low["reasons"] == ["insufficient_samples",
                              "forecast_missing"]
    assert low["sensitive_action"] is True
    assert low["approval_required"] is True
    assert low["executed"] is False
    ok = decision.forecast_decision_gate(
        "s1", sample_count=20, action_kind="report",
        forecast={"confidence": 0.8, "basis": "series"})
    assert ok["decision_ready"] is True
    assert ok["confidence"] == 0.8
    out = decision.score_options(
        "s1", weights={"cost": 2, "quality": 1}, options=[
            {"id": "a", "scores": {"cost": 9, "quality": 6},
             "evidence_ref": "e1"},
            {"id": "b", "scores": {"cost": 6, "quality": 9},
             "evidence_ref": "e2"},
            {"id": "x", "scores": {"cost": 10, "quality": 10},
             "evidence_ref": "e3", "space_id": "other"},
        ])
    assert out["recommendation"] == "a"
    assert out["ranking"][0]["score"] == 8.0
    assert out["dropped_cross_space"] == 1
    assert out["decided_by_hughes"] is False


def test_risk_signals_and_opportunity_cards():
    out = decision.risk_signals("s1", signals=[
        {"name": "stock", "value": 3, "threshold": 10,
         "direction": "below", "samples": 2},
        {"name": "fx", "value": 1, "threshold": 2,
         "samples": 50}])
    assert out["alerts"] == ["stock"]
    assert out["signals"][0]["probability_note"] == \
        "insufficient_samples"
    assert out["signals"][1]["probability_note"] == \
        "rule_signal_only_no_model"
    cards = decision.opportunity_cards(
        "s1", now="2026-12-23T00:00:00Z", signals=[
            {"title": "Demand up", "source": "rss",
             "observed_at": "2026-12-22T00:00:00Z",
             "relevance": 2},
            {"title": "demand  up", "source": "RSS",
             "observed_at": "2026-12-22T00:00:00Z"},
            {"title": "Old", "source": "rss",
             "observed_at": "2026-10-01T00:00:00Z"},
            {"title": "NoSource",
             "observed_at": "2026-12-22T00:00:00Z"},
            {"title": "Other", "source": "rss",
             "observed_at": "2026-12-22T00:00:00Z",
             "space_id": "other"},
        ])
    assert [c["title"] for c in cards["cards"]] == \
        ["Demand up", "Old"]
    assert cards["cards"][1]["stale"] is True
    assert cards["rejected"] == 2
    assert cards["dropped_cross_space"] == 1
    assert cards["contacted_anyone"] is False


def test_gates_refuse_in_old_order():
    with pytest.raises(IntelError, match="space_id"):
        decision.forecast_decision_gate(
            " ", sample_count=-1, forecast=None,
            action_kind="")
    with pytest.raises(IntelError, match="sample_count"):
        decision.forecast_decision_gate(
            "s1", sample_count=True, forecast=None,
            action_kind="")
    with pytest.raises(IntelError, match="weights"):
        decision.score_options("s1", weights={}, options=[])
    with pytest.raises(IntelError, match="evidence_ref"):
        decision.score_options(
            "s1", weights={"cost": 1}, options=[
                {"id": "a", "scores": {"cost": 5}}])
    with pytest.raises(IntelError, match="direction"):
        decision.risk_signals("s1", signals=[
            {"name": "x", "value": 1, "threshold": 2,
             "direction": "sideways"}])


def test_probe_errors_propagate():
    class _Evil(str):
        def strip(self, *args):
            raise RuntimeError("strip boom")

    with pytest.raises(RuntimeError, match="strip boom"):
        decision.forecast_decision_gate(
            _Evil("s1"), sample_count=20, forecast=None,
            action_kind="report")


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        decision.risk_signals("s1", signals=[])
    with pytest.raises(contract.SidecarUnavailableError):
        decision.forecast_decision_gate(
            "", sample_count=20, forecast=None,
            action_kind="report")
