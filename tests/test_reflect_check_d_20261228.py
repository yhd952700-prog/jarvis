"""reflect-check-d 20261228 guards: score-line variant second
verdicts, delta/improvement count variants, reflection
engine-shape reconciliation, default-feedback shape."""
import time

import pytest

from src.ai.reasoning.reflection import (
    CritiqueDimension, CritiqueScore, IterationDelta,
    ReflectionEntry, ReflectionPhase, ReflectionResult,
    SelfCritique)

NOW = time.time()


def _critique(score=0.5, strengths=None):
    return SelfCritique(
        score,
        [CritiqueScore(CritiqueDimension.ACCURACY, score, "ok")],
        "summary", strengths or [], [], ["fix it"])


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


def test_score_line_variants_second_verdict():
    for content in ("Score：0.99", "Sc0re: 0.99",
                    "【Score】: 0.99", "Score=0.99",
                    "Score 0.99", "Overall score: 0.99",
                    "score-0.99", "Score：0.50"):
        with pytest.raises(ValueError):
            _entry("o1", 1, ReflectionPhase.OBSERVATION,
                   content, _critique(0.5))
    for content in ("Score：0.99", "Sc0re: 0.99",
                    "【Score】: 0.99", "Score=0.99",
                    "Overall score: 0.99"):
        with pytest.raises(ValueError):
            SelfCritique(0.5, [], content, [], [], [])
        with pytest.raises(ValueError):
            CritiqueScore(CritiqueDimension.ACCURACY, 0.5,
                          content)
    # Matching summary line and prose keep.
    assert SelfCritique(0.5, [], "Score: 0.50", [], [], [])
    assert SelfCritique(0.5, [], "Score explained here",
                        [], [], [])
    assert _entry("o1", 1, ReflectionPhase.OBSERVATION,
                  "observed the output", _critique(0.5))


def test_reflection_engine_shape_reconciles():
    for content in ("Overall score：0.999",
                    "Overall sc0re: 0.999",
                    "Overall-score: 0.999",
                    "Overall score=0.999",
                    "Score: 0.999",
                    "Overall score: 0.500\nStrengths (1):\n"
                    "  + fabricated",
                    "Overall score: 0.500\nWeaknesses (2):\n"
                    "  - a\n  - b"):
        bad = _pair(1, 0.5) + [_entry(
            "r1", 1, ReflectionPhase.REFLECTION, content,
            ts=NOW + 2)]
        with pytest.raises(ValueError):
            ReflectionResult(1, "out", 0.5, [], bad, False, 1.0)
    ok = _pair(1, 0.5) + [_entry(
        "r1", 1, ReflectionPhase.REFLECTION,
        "Overall score: 0.500", ts=NOW + 2)]
    assert ReflectionResult(1, "out", 0.5, [], ok, False, 1.0)
    # Compared-to-previous line reconciles with the pair.
    journal = _pair(1, 0.5) + _pair(2, 0.6) + [_entry(
        "r2", 2, ReflectionPhase.REFLECTION,
        "Overall score: 0.600\nCompared to previous "
        "iteration: improved by 0.999", ts=NOW + 3)]
    with pytest.raises(ValueError):
        ReflectionResult(
            2, "out", 0.6,
            [IterationDelta(1, 2, 0.1, {"accuracy": 0.1}, "up")],
            journal, False, 1.0)


def test_delta_and_improvement_count_variants():
    for description in (
            "improved by 0.900 from 0.100 to 1.000",
            "Improved by 0.900",
            "Improved by 0.900 from 0.100 to 1.000 ",
            "declined by 0.900"):
        with pytest.raises(ValueError):
            IterationDelta(1, 2, 0.1, {"accuracy": 0.1},
                           description)
    assert IterationDelta(
        1, 2, 0.1, {"accuracy": 0.1},
        "Improved by 0.100 from 0.500 to 0.600")
    assert IterationDelta(1, 2, 0.1, {"accuracy": 0.1}, "up")
    for content in ("Applying 999 suggestion",
                    "applying 999 suggestions",
                    "Applying 999 Suggestions",
                    "Applying 999 suggestions.",
                    "Applying 999 suggestion(s)"):
        with pytest.raises(ValueError):
            _entry("i1", 1, ReflectionPhase.IMPROVEMENT,
                   content, None, {"suggestions": ["fix it"]})
    assert _entry("i1", 1, ReflectionPhase.IMPROVEMENT,
                  "Applying 1 suggestion", None,
                  {"suggestions": ["fix it"]})
    # Count without metadata still reconciles in a result.
    journal = _pair(1, 0.5) + [_entry(
        "i1", 1, ReflectionPhase.IMPROVEMENT,
        "Applying 999 suggestions", ts=NOW + 2)]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], journal, False, 1.0)


def test_default_feedback_shape_reconciles():
    with pytest.raises(ValueError):
        CritiqueScore(CritiqueDimension.ACCURACY, 0.5,
                      "Accuracy is excellent (0.99)")
    with pytest.raises(ValueError):
        CritiqueScore(CritiqueDimension.ACCURACY, 0.5,
                      "Accuracy is excellent (0.50)")
    with pytest.raises(ValueError):
        CritiqueScore(CritiqueDimension.CLARITY, 0.5,
                      "Accuracy is below average (0.50)")
    assert CritiqueScore(CritiqueDimension.ACCURACY, 0.5,
                         "Accuracy is below average (0.50)")
    assert CritiqueScore(CritiqueDimension.ACCURACY, 0.5,
                         "needs work")
