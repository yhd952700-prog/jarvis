"""reflect-check-c 20261228 guards: engine legit flow, journal
evidence completeness, content/metadata second verdicts,
shadow duplicate entry ids."""
import time

import pytest

from src.ai.reasoning.reflection import (
    CritiqueDimension, CritiqueScore, IterationDelta,
    ReflectionEngine, ReflectionEntry, ReflectionPhase,
    ReflectionResult, SelfCritique)

NOW = time.time()


def _critique(score=0.5, suggestions=None, strengths=None):
    return SelfCritique(
        score,
        [CritiqueScore(CritiqueDimension.ACCURACY, score, "ok")],
        "summary", strengths or [], [], suggestions or ["fix it"])


def _entry(eid, iteration, phase, content="c", critique=None,
           metadata=None, ts=None):
    return ReflectionEntry(eid, iteration, phase, content, critique,
                           metadata or {}, NOW if ts is None else ts)


def _pair(i, score):
    return [
        _entry(f"a{i}", i, ReflectionPhase.ACTION, "out",
               ts=NOW + i),
        _entry(f"o{i}", i, ReflectionPhase.OBSERVATION,
               f"Score: {score:.2f}", _critique(score),
               {"score": score}, NOW + i)]


def test_engine_legit_flow_and_initial_output():
    engine = ReflectionEngine(
        max_iterations=2, target_score=0.99,
        convergence_threshold=0)
    scores = iter([0.5, 0.6])
    result = engine.reflect(
        lambda ctx, critique=None: "out",
        lambda output, ctx: _critique(next(scores)))
    assert result.iterations == 2
    assert result.improvements[0].overall_change == pytest.approx(0.1)
    assert result.to_dict()["journal"]
    # Declining delta wording is judged text too.
    engine = ReflectionEngine(
        max_iterations=2, target_score=0.99,
        convergence_threshold=0)
    scores = iter([0.6, 0.5])
    result = engine.reflect(
        lambda ctx, critique=None: "out",
        lambda output, ctx: _critique(next(scores)))
    assert result.final_score == 0.5
    # Initial output is iteration 1's action, not a missing
    # action with iterations=0 beside a critique.
    engine = ReflectionEngine(max_iterations=1, target_score=0.4)
    result = engine.reflect(
        lambda ctx, critique=None: "generated",
        lambda output, ctx: _critique(0.5),
        initial_output="initial")
    assert result.iterations == 1
    assert result.final_output == "initial"
    assert result.journal[0].phase is ReflectionPhase.ACTION
    assert result.journal[0].content == "initial"


def test_journal_evidence_completeness():
    # Critique gap / starts late / stale last critique /
    # iteration labels beyond the headline / extra phase
    # iteration all fabricated evidence beside the headline.
    gap = _pair(1, 0.5) + [
        _entry("a2", 2, ReflectionPhase.ACTION, "out", ts=NOW + 2),
        ] + _pair(3, 0.6)
    with pytest.raises(ValueError):
        ReflectionResult(
            3, "out", 0.6,
            [IterationDelta(1, 3, 0.1, {"accuracy": 0.1}, "up")],
            gap, False, 1.0)
    late = [_entry("a1", 1, ReflectionPhase.ACTION, "out")] \
        + _pair(2, 0.5)
    with pytest.raises(ValueError):
        ReflectionResult(2, "out", 0.5, [], late, False, 1.0)
    stale = _pair(1, 0.5) + [
        _entry("a2", 2, ReflectionPhase.ACTION, "out", ts=NOW + 2)]
    with pytest.raises(ValueError):
        ReflectionResult(2, "out", 0.5, [], stale, False, 1.0)
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], _pair(5, 0.5),
                         False, 1.0)
    extra = _pair(1, 0.5) + [
        _entry("r2", 2, ReflectionPhase.REFLECTION, "x",
               ts=NOW + 2)]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], extra, False, 1.0)
    # Action-only summary journal keeps the prior contract.
    ok = ReflectionResult(
        1, "out", 0.0, [],
        [_entry("a1", 1, ReflectionPhase.ACTION, "out")],
        False, 1.0)
    assert ok.final_score == 0.0


def test_content_second_verdicts():
    for content in ("score: 0.99", " Score: 0.99",
                    "Score : 0.99", "score: 0.50"):
        with pytest.raises(ValueError):
            _entry("o1", 1, ReflectionPhase.OBSERVATION,
                   content, _critique(0.5))
    bad = _pair(1, 0.5) + [_entry(
        "r1", 1, ReflectionPhase.REFLECTION,
        "Overall score: 0.999", ts=NOW + 2)]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], bad, False, 1.0)
    with pytest.raises(ValueError):
        _entry("i1", 1, ReflectionPhase.IMPROVEMENT,
               "Applying 999 suggestions", None,
               {"suggestions": ["fix it"]})
    assert _entry("i1", 1, ReflectionPhase.IMPROVEMENT,
                  "Applying 1 suggestions", None,
                  {"suggestions": ["fix it"]})
    with pytest.raises(ValueError):
        IterationDelta(1, 2, 0.1, {"accuracy": 0.1},
                       "Improved by 0.900 from 0.100 to 1.000")
    assert IterationDelta(
        1, 2, 0.1, {"accuracy": 0.1},
        "Improved by 0.100 from 0.500 to 0.600")
    # Summary / dimension feedback score lines contradicting
    # their own judged score are a second verdict.
    with pytest.raises(ValueError):
        SelfCritique(0.5, [], "Score: 0.99", [], [], [])
    with pytest.raises(ValueError):
        CritiqueScore(CritiqueDimension.ACCURACY, 0.5,
                      "Score: 0.99")
    assert SelfCritique(0.5, [], "Score: 0.50", [], [], [])


def test_metadata_verdict_keys_and_placement():
    for metadata in (
            {"final_score": 0.99}, {"converged": True},
            {"iterations": 99}, {"overall_score": 0.99},
            {"sc0re": 0.99}, {"final_sc0re": 0.99},
            {"from_iteration": 1}, {"dimension_changes": {}}):
        with pytest.raises(ValueError):
            _entry("a1", 1, ReflectionPhase.ACTION, "out",
                   None, metadata)
    # strengths/weaknesses are reserved lists reconciled
    # with the critique, like suggestions.
    with pytest.raises(ValueError):
        _entry("o1", 1, ReflectionPhase.OBSERVATION,
               "Score: 0.50", _critique(0.5),
               {"strengths": ["great"]})
    ok = _entry("o1", 1, ReflectionPhase.OBSERVATION,
                "Score: 0.50", _critique(0.5, strengths=["good"]),
                {"strengths": ["good"]})
    assert ok.metadata["strengths"] == ["good"]
    # Reserved score metadata on the action entry is a
    # second verdict placement (engine writes it on
    # observation/reflection only).
    bad = [_entry("a1", 1, ReflectionPhase.ACTION, "out",
                  None, {"score": 0.5})] + _pair(1, 0.5)[1:]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], bad, False, 1.0)


def test_shadow_duplicate_entry_ids():
    bad = [_entry("Ref_1", 1, ReflectionPhase.ACTION, "out"),
           _entry("ref_1", 1, ReflectionPhase.OBSERVATION,
                  "Score: 0.50", _critique(0.5), {"score": 0.5})]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], bad, False, 1.0)
