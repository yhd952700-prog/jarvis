"""reflect-check-b 20261228 guards: shadow metadata keys,
metadata second verdicts, critique phase/evidence completeness,
safe repr, second-spelling entry ids, QP secret text."""
import time

import pytest

from src.ai.reasoning.reflection import (
    CritiqueDimension, CritiqueScore, IterationDelta,
    ReflectionEngine, ReflectionEntry, ReflectionPhase,
    ReflectionResult, SelfCritique)

SECRET = "sk-" + "A" * 40
NOW = time.time()


def _critique(score=0.5, suggestions=None):
    return SelfCritique(score, [], "summary", [], [],
                        suggestions or ["fix it"])


def _entry(eid, iteration, phase, content="c", critique=None,
           metadata=None, ts=None):
    return ReflectionEntry(eid, iteration, phase, content, critique,
                           metadata or {}, NOW if ts is None else ts)


def test_shadow_and_second_verdict_metadata_refused():
    for metadata in (
            {" score": 999}, {"Score": 999}, {"Ｓｃｏｒｅ": 999},
            {"&#115;core": 999}, {"score": 999},
            {"iteration": True}, {" iteration": 999},
            {"previous_score": 999}, {"phase": "improvement"},
            {"entry_id": "x"}, {"content": "x"}):
        with pytest.raises(ValueError):
            _entry("ref_1", 1, ReflectionPhase.OBSERVATION,
                   "Score: 0.50", _critique(), metadata)
    # Engine-shaped metadata keeps.
    ok = _entry("ref_1", 1, ReflectionPhase.REFLECTION, "x",
                None, {"score": 0.5, "previous_score": None})
    assert ok.to_dict()["metadata"]["score"] == 0.5
    ok = _entry("ref_1", 1, ReflectionPhase.IMPROVEMENT, "x",
                None, {"suggestions": ["fix it"]})
    assert ok.to_dict()["metadata"]["suggestions"] == ["fix it"]


def test_critique_phase_and_result_evidence():
    with pytest.raises(ValueError):
        _entry("ref_1", 1, ReflectionPhase.ACTION, "out",
               _critique(0.9))
    delta = IterationDelta(1, 2, 0.9, {"accuracy": 0.9}, "jump")
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [delta], [], True, 1.0)
    entries = []
    for i, score in ((1, 0.4), (2, 0.9)):
        entries.append(_entry(f"a{i}", i, ReflectionPhase.ACTION,
                              "out", ts=NOW + i))
        entries.append(_entry(
            f"o{i}", i, ReflectionPhase.OBSERVATION,
            f"Score: {score:.2f}", _critique(score),
            {"score": score}, NOW + i))
    with pytest.raises(ValueError):  # two critiques, delta missing
        ReflectionResult(2, "out", 0.9, [], entries, True, 1.0)
    good_delta = IterationDelta(1, 2, 0.5, {}, "up")
    assert ReflectionResult(
        2, "out", 0.9, [good_delta], entries, True,
        1.0).to_dict()["final_score"] == 0.9
    # Reflection metadata contradicting the journal critique.
    bad = entries[:2] + [_entry(
        "r1", 1, ReflectionPhase.REFLECTION, "x", None,
        {"score": 0.9, "previous_score": 0.1}, NOW + 3)]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.4, [], bad, False, 1.0)
    # Phase order, decreasing timestamps, score content mismatch.
    bad = [_entry("i1", 1, ReflectionPhase.IMPROVEMENT, "x"),
           _entry("a1", 1, ReflectionPhase.ACTION, "out")]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.0, [], bad, True, 1.0)
    bad = [_entry("a1", 1, ReflectionPhase.ACTION, "out", ts=NOW),
           _entry("o1", 1, ReflectionPhase.OBSERVATION,
                  "Score: 0.50", _critique(), {}, NOW - 100)]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], bad, False, 1.0)
    with pytest.raises(ValueError):
        _entry("o1", 1, ReflectionPhase.OBSERVATION,
               "Score: 0.99", _critique())


def test_delta_dimension_completeness():
    def dim_critique(score):
        return SelfCritique(
            score,
            [CritiqueScore(CritiqueDimension.ACCURACY, score, "fb")],
            "summary", [], [], [])

    entries = []
    for i, score in ((1, 0.4), (2, 0.9)):
        entries.append(_entry(f"a{i}", i, ReflectionPhase.ACTION,
                              "out", ts=NOW + i))
        entries.append(_entry(
            f"o{i}", i, ReflectionPhase.OBSERVATION,
            f"Score: {score:.2f}", dim_critique(score), {},
            NOW + i))
    with pytest.raises(ValueError):
        ReflectionResult(
            2, "out", 0.9, [IterationDelta(1, 2, 0.5, {}, "up")],
            entries, True, 1.0)
    assert ReflectionResult(
        2, "out", 0.9,
        [IterationDelta(1, 2, 0.5, {"accuracy": 0.5}, "up")],
        entries, True, 1.0).to_dict()["final_score"] == 0.9


def test_repr_never_echoes_tampered_or_output():
    delta = IterationDelta(1, 2, 0.1, {}, "d")
    delta.description = SECRET
    assert SECRET not in repr(delta)
    entry = _entry("ref_1", 1, ReflectionPhase.ACTION, "c")
    entry.content = SECRET
    assert SECRET not in repr(entry)
    result = ReflectionResult(1, SECRET, 0.5, [], [], True, 1.0)
    assert SECRET not in repr(result)
    assert "ref_1" in repr(_entry(
        "ref_1", 1, ReflectionPhase.ACTION, "c"))


def test_entry_id_second_spelling_and_qp_secret():
    for eid in ("alice。", "alice／bob", "alice‐bob", " alice",
                "alice "):
        with pytest.raises(ValueError):
            _entry(eid, 1, ReflectionPhase.ACTION, "c")
    assert _entry("ref_001", 1, ReflectionPhase.ACTION, "c")
    for text in ("=73k-" + "A" * 40, "sk=2D" + "A" * 40):
        with pytest.raises(ValueError):
            _entry("ref_1", 1, ReflectionPhase.ACTION, text)
    assert _entry("ref_1", 1, ReflectionPhase.ACTION,
                  "a=20b, fish & chips")


def test_engine_still_runs_and_caps():
    engine = ReflectionEngine(max_iterations=3, target_score=0.99)
    scores = iter([0.4, 0.6, 0.6])
    result = engine.reflect(
        lambda ctx, critique=None: "out",
        lambda output, ctx: _critique(next(scores)), context="x")
    assert result.to_dict()["journal"]
    assert result.improvements
    with pytest.raises(ValueError):
        engine.create_critique(
            0.5, {f"d{i}": 0.5 for i in range(200)})
