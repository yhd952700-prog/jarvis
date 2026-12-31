"""智能20 薄切片测试：先红后绿，含跨 Space 负测与 fail-closed。"""
import pytest

from src.intelligence import (
    ExperienceLedger,
    IntelError,
    causal_check,
    clarification_policy,
    conflict_scan,
    emotion_triage,
    eval_verdict,
    extractive_summary,
    forecast_decision_gate,
    graph_path_check,
    intent_gate,
    memory_consolidation_plan,
    multimodal_manifest,
    opportunity_cards,
    plan_validate,
    postmortem_check,
    retry_gate,
    risk_signals,
    rule_recommend,
    score_options,
    state_sandbox,
)

S = "space-a"


def test_forecast_gate_insufficient_and_ready():
    low = forecast_decision_gate(S, sample_count=3, forecast=None, action_kind="order")
    assert low["decision_ready"] is False
    assert low["executed"] is False
    assert "insufficient_samples" in low["reasons"]
    ok = forecast_decision_gate(
        S, sample_count=20, action_kind="report",
        forecast={"confidence": 0.8, "basis": "forecast_series R2"})
    assert ok["decision_ready"] is True
    assert ok["approval_required"] is True
    with pytest.raises(IntelError):
        forecast_decision_gate("", sample_count=20, forecast=None, action_kind="x")


def test_score_options_weights_evidence_cross_space():
    out = score_options(S, weights={"cost": 2, "quality": 1}, options=[
        {"id": "a", "scores": {"cost": 9, "quality": 6}, "evidence_ref": "e1"},
        {"id": "b", "scores": {"cost": 6, "quality": 9}, "evidence_ref": "e2"},
        {"id": "x", "scores": {"cost": 10, "quality": 10},
         "evidence_ref": "e3", "space_id": "space-b"},
    ])
    assert out["recommendation"] == "a"
    assert out["dropped_cross_space"] == 1
    assert abs(sum(out["weights"].values()) - 1.0) < 1e-9
    with pytest.raises(IntelError):
        score_options(S, weights={"cost": 1}, options=[
            {"id": "a", "scores": {"cost": 5}}])


def test_risk_signals_no_fake_probability():
    out = risk_signals(S, signals=[
        {"name": "stock", "value": 3, "threshold": 10, "direction": "below", "samples": 2},
        {"name": "fx", "value": 1, "threshold": 2, "samples": 50}])
    assert out["alerts"] == ["stock"]
    assert all(s["probability"] is None for s in out["signals"])
    assert out["auto_action_taken"] is False


def test_opportunity_cards_dedupe_stale_source_required():
    out = opportunity_cards(S, now="2026-12-23T00:00:00Z", signals=[
        {"title": "Demand up", "source": "rss", "observed_at": "2026-12-22T00:00:00Z", "relevance": 2},
        {"title": "demand  up", "source": "RSS", "observed_at": "2026-12-22T00:00:00Z"},
        {"title": "Old", "source": "rss", "observed_at": "2026-10-01T00:00:00Z"},
        {"title": "NoSource", "observed_at": "2026-12-22T00:00:00Z"},
        {"title": "Other", "source": "rss", "observed_at": "2026-12-22T00:00:00Z", "space_id": "b"},
    ])
    assert [c["title"] for c in out["cards"]] == ["Demand up", "Old"]
    assert out["cards"][1]["stale"] is True
    assert out["rejected"] == 2
    assert out["dropped_cross_space"] == 1
    assert out["contacted_anyone"] is False


def test_retry_gate_rules():
    assert retry_gate(S, attempts=[], action_kind="build")["auto_retry"] is True
    twice = retry_gate(S, attempts=[{"failure_class": "oom"}, {"failure_class": "oom"}],
                       action_kind="build")
    assert twice["verdict"] == "switch_route_same_failure_twice"
    sensitive = retry_gate(S, attempts=[], action_kind="send")
    assert sensitive["auto_retry"] is False
    assert sensitive["approval_required"] is True
    capped = retry_gate(S, attempts=[{"failure_class": c} for c in "abc"],
                        action_kind="build", max_attempts=3)
    assert capped["verdict"] == "stop_max_attempts"


def test_postmortem_and_experience_ledger():
    bad = postmortem_check(S, record={"root_cause": "x"})
    assert bad["complete"] is False
    assert "evidence_ref" in bad["missing"]
    multi = postmortem_check(S, record={
        "root_cause": "x", "evidence_ref": "e", "preventive_action": "y",
        "changed_variable": ["a", "b"]})
    assert multi["complete"] is False
    assert multi["multiple_variables_changed"] is True
    ledger = ExperienceLedger()
    ledger.add(S, key="k", text="rule one", evidence_ref="e1", scope="build")
    conflict = ledger.add(S, key="k", text="rule two", evidence_ref="e2", scope="build")
    assert conflict["conflict"] is True
    assert conflict["auto_applied"] is False
    assert len(ledger.list(S)) == 2
    assert ledger.list("space-b") == []
    with pytest.raises(IntelError):
        ledger.add(S, key="k", text="t", evidence_ref="", scope="build")


def test_causal_guard_and_sandbox_not_world_model():
    out = causal_check(S, edges=[["price", "demand"], ["season", "demand"]],
                       treatment="price", outcome="demand",
                       confounders_declared=False, sample_count=10,
                       refutation_done=False)
    assert out["identifiable"] is False
    assert out["effect_estimate"] is None
    cyclic = causal_check(S, edges=[["a", "b"], ["b", "a"]], treatment="a",
                          outcome="b", confounders_declared=True,
                          sample_count=100, refutation_done=True)
    assert "graph_has_cycle" in cyclic["reasons"]
    sim = state_sandbox(S, initial={"stock": 10, "cash": 100},
                        transitions=[{"deltas": {"stock": -3, "cash": 30}}],
                        nonnegative_keys=["stock"])
    assert sim["final"] == {"stock": 7.0, "cash": 130.0}
    assert sim["is_world_model"] is False
    with pytest.raises(IntelError):
        state_sandbox(S, initial={"stock": 1},
                      transitions=[{"deltas": {"stock": -2}}],
                      nonnegative_keys=["stock"])


def test_eval_verdict_deterministic_beats_judge():
    fail = eval_verdict(S, deterministic_checks=[{"name": "tests", "passed": False}],
                        judge_score=0.99)
    assert fail["verdict"] == "fail"
    none = eval_verdict(S, deterministic_checks=[], judge_score=0.99)
    assert none["verdict"].startswith("insufficient")
    ok = eval_verdict(S, deterministic_checks=[{"name": "tests", "passed": True}])
    assert ok["verdict"] == "pass"


def test_plan_validate_cycle_sensitive_caps():
    ok = plan_validate(S, steps=[
        {"id": "a"}, {"id": "b", "deps": ["a"], "kind": "send",
                      "approval_required": True}])
    assert ok["valid"] is True
    assert ok["topological_order"] == ["a", "b"]
    bad = plan_validate(S, steps=[
        {"id": "a", "deps": ["b"]}, {"id": "b", "deps": ["a"]},
        {"id": "c", "kind": "payment"}])
    assert bad["valid"] is False
    assert "dependency_cycle" in bad["problems"]
    assert any(p.startswith("sensitive_step") for p in bad["problems"])


def test_clarification_and_conflict_scan():
    assert clarification_policy(S, missing_params=["date"], risk="high",
                                reversible=False)["action"].startswith("ask")
    assert clarification_policy(S, missing_params=["format"], risk="low",
                                reversible=True)["action"] == "proceed_with_stated_assumption"
    out = conflict_scan(S, records=[
        {"key": "price", "value": 10, "source": "old", "updated_at": "2026-01-01"},
        {"key": "price", "value": 12, "source": "new", "updated_at": "2026-12-01"},
        {"key": "price", "value": 99, "source": "other", "space_id": "b"}])
    assert len(out["conflicts"]) == 1
    assert out["conflicts"][0]["auto_resolved"] is False
    assert out["conflicts"][0]["suggested_newest_source"] == "new"
    assert out["dropped_cross_space"] == 1


def test_recommend_intent_emotion_multimodal():
    rec = rule_recommend(S, preferences={"skincare": 2}, items=[
        {"id": "a", "tags": ["skincare"], "quality": 5},
        {"id": "b", "tags": ["apparel"], "quality": 9}])
    assert rec["recommendations"][0]["id"] == "a"
    assert rec["model_used"] is False
    pay = intent_gate(S, text="请付款给供应商")
    assert pay["intent"] == "payment"
    assert pay["permission_granted"] is False
    assert intent_gate(S, text="hello there")["intent"] == "unknown"
    queue = emotion_triage(S, messages=[
        {"id": "m1", "sentiment_score": 0.5, "subject_kind": "customer"},
        {"id": "m2", "sentiment_score": -0.9, "subject_kind": "customer"}])
    assert queue["queue"][0]["id"] == "m2"
    with pytest.raises(IntelError):
        emotion_triage(S, messages=[
            {"id": "m", "sentiment_score": -0.5, "subject_kind": "owner"}])
    manifest = multimodal_manifest(S, items=[
        {"modality": "image", "ref": "img-1"},
        {"modality": "audio", "ref": "aud-1", "engine_status": "unavailable"}])
    assert manifest["complete"] is False
    assert manifest["fabricated"] is False
    with pytest.raises(IntelError):
        multimodal_manifest(S, items=[{"modality": "image"}])


def test_graph_summary_memory_plan():
    graph = graph_path_check(S, at_time="2026-12-23T00:00:00Z", triples=[
        {"subject": "a", "predicate": "owns", "object": "b",
         "valid_from": "2026-01-01T00:00:00Z"},
        {"subject": "a", "predicate": "owned", "object": "c",
         "valid_from": "2025-01-01T00:00:00Z", "valid_to": "2025-12-31T00:00:00Z"},
        {"subject": "x", "predicate": "y", "object": "z",
         "valid_from": "2026-01-01T00:00:00Z", "space_id": "b"}])
    assert len(graph["active"]) == 1
    assert len(graph["expired"]) == 1
    assert graph["dropped_cross_space"] == 1
    summary = extractive_summary(S, max_sentences=1, sentences=[
        {"text": "Sales rose 25% in December sales.", "source_ref": "doc-1"},
        {"text": "Weather was mild.", "source_ref": "doc-2"}])
    assert "25%" in summary["numbers_in_summary"]
    assert summary["source_refs"]
    assert summary["model_used"] is False
    plan = memory_consolidation_plan(S, now="2026-12-23T00:00:00Z", entries=[
        {"id": "1", "text": "Same fact"},
        {"id": "2", "text": "same  fact"},
        {"id": "3", "text": "old", "expires_at": "2026-01-01T00:00:00Z"},
        {"id": "4", "text": "other", "space_id": "b"}])
    assert plan["duplicate_groups"] == [["1", "2"]]
    assert plan["expired_ids"] == ["3"]
    assert plan["deletes_performed"] is False
    assert plan["dropped_cross_space"] == 1
