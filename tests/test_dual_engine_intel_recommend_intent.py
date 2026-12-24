"""Intel recommend-intent judgement sole authority is
the TS core (dual270 A): src/intelligence/
recommend_intent.py judges through
sidecar/src/intel-recommend-intent-judgement.ts via
the resident test transport injected in conftest;
only typed facts cross IPC and a core outage fails
closed."""
from __future__ import annotations

import pytest

import src.dual_engine.intel_recommend_intent_judgement as contract
from src.intelligence import recommend_intent
from src.intelligence._common import IntelError


def test_rule_recommend_ranking_and_reasons():
    out = recommend_intent.rule_recommend(
        "s1",
        items=[{"id": "b", "tags": ["x", "y"], "quality": 10},
               {"id": "a", "tags": ["x"], "quality": 0},
               {"id": "c", "tags": [], "space_id": "other"}],
        preferences={"x": 2, "y": -1})
    assert [r["id"] for r in out["recommendations"]] == ["a", "b"]
    assert out["recommendations"][0]["reasons"] == ["tag:x"]
    assert out["recommendations"][1]["score"] == 2.0
    assert out["model_used"] is False
    assert out["mode"] == "rule_cold_start"
    assert out["dropped_cross_space"] == 1


def test_intent_gate_high_risk_never_grants():
    pay = recommend_intent.intent_gate("s1", text="Please PAY now")
    assert pay["intent"] == "payment"
    assert pay["high_risk"] is True
    assert pay["approval_required"] is True
    assert pay["permission_granted"] is False
    read = recommend_intent.intent_gate("s1", text="show the list")
    assert read["intent"] == "create" or read["intent"] == "read"
    unknown = recommend_intent.intent_gate("s1", text="hello there")
    assert unknown["intent"] == "unknown"
    assert unknown["approval_required"] is False


def test_emotion_triage_priority_and_owner_refusal():
    out = recommend_intent.emotion_triage(
        "s1", messages=[
            {"id": "m1", "sentiment_score": 0.5},
            {"id": "m2", "sentiment_score": -0.9},
            {"id": "m3", "sentiment_score": -0.1}])
    assert [m["id"] for m in out["queue"]] == ["m2", "m3", "m1"]
    assert out["queue"][0]["priority"] == "human_first"
    assert out["auto_replied"] is False
    with pytest.raises(IntelError, match="owner emotion"):
        recommend_intent.emotion_triage(
            "s1", messages=[{"id": "x", "subject_kind": "owner",
                             "sentiment_score": 0}])


def test_multimodal_manifest_complete_flag():
    out = recommend_intent.multimodal_manifest(
        "s1", items=[{"modality": "text", "ref": "r1"},
                     {"modality": "image", "ref": "r2",
                      "engine_status": "unavailable"}])
    assert out["complete"] is False
    assert out["fabricated"] is False
    assert out["items"][1]["understood"] is False
    with pytest.raises(IntelError, match="unknown modality"):
        recommend_intent.multimodal_manifest(
            "s1", items=[{"modality": "smell", "ref": "r"}])


def test_contract_and_fail_closed(monkeypatch):
    assert frozenset({
        "rule_recommend", "intent_gate",
        "emotion_triage",
        "multimodal_manifest"}) == contract.METHODS
    req = contract.build_request("intent_gate", "s1", {})
    assert req["method"] == "intent_gate"
    with pytest.raises(contract.IntelRecommendIntentContractError):
        contract.build_request("nope", "s1", {})

    def down(_request):
        raise RuntimeError("core down")

    client = contract.IntelRecommendIntentClient(down)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(contract.SidecarUnavailableError):
        recommend_intent.intent_gate("s1", text="pay")
