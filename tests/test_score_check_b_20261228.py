"""Score-check-b guard: critique scores fail-closed (20261228).

Reflection critique scores were unjudged: overall 999 passed and
converged, NaN became final_score, string/evil-float scores crashed
formatting, duplicate dimensions coexisted, secret text rode
summary/feedback, garbage target/threshold rode the engine, and
score_or_none itself crashed on huge ints and kept -0.0.
"""
import math

import pytest

from src.ai.reasoning.reflection import (
    CritiqueDimension, CritiqueScore, ReflectionEngine, SelfCritique)
from src.common.score_value import score_or_none

SECRET = "sk-" + "a" * 32
ACC = CritiqueDimension.ACCURACY


def _critique(score=0.9, **kw):
    kw.setdefault("scores", [CritiqueScore(ACC, score, "ok")])
    kw.setdefault("summary", "fine")
    kw.setdefault("strengths", ["good"])
    kw.setdefault("weaknesses", [])
    kw.setdefault("suggestions", ["keep"])
    return SelfCritique(overall_score=score, **kw)


def test_score_authority_huge_int_and_negative_zero():
    assert score_or_none(10 ** 400) is False
    assert score_or_none(-(10 ** 400)) is False
    assert math.copysign(1, score_or_none(-0.0)) == 1
    assert score_or_none(1) == 1.0 and score_or_none(0) == 0.0


def test_critique_construction_judged():
    for bad in (999, -5, float("nan"), float("inf"), "0.9", True,
                10 ** 400, None, [0.9]):
        with pytest.raises(ValueError):
            _critique(bad)
        with pytest.raises(ValueError):
            CritiqueScore(ACC, bad, "ok")
    with pytest.raises(ValueError):  # duplicate dimension
        _critique(0.9, scores=[CritiqueScore(ACC, 0.1, "a"),
                               CritiqueScore(ACC, 0.9, "b")])
    with pytest.raises(ValueError):  # secret / shadow / container text
        _critique(0.9, summary=SECRET)
    with pytest.raises(ValueError):
        CritiqueScore(ACC, 0.9, SECRET)
    with pytest.raises(ValueError):
        _critique(0.9, strengths="abc")
    with pytest.raises(ValueError):
        _critique(0.9, strengths=[SECRET])
    with pytest.raises(ValueError):  # dimension must be the enum
        CritiqueScore("accuracy", 0.9, "ok")
    ok = _critique(0.7)
    assert ok.passed is True and ok.to_dict()["overall_score"] == 0.7
    assert math.copysign(1, _critique(-0.0).overall_score) == 1


def test_tampered_critique_never_passes_or_echoes():
    critique = _critique(0.9)
    critique.overall_score = 999
    assert critique.passed is False
    with pytest.raises(ValueError):
        critique.to_dict()
    critique.overall_score = float("nan")
    assert critique.passed is False
    critique2 = _critique(0.9)
    critique2.summary = SECRET
    with pytest.raises(ValueError) as exc:
        critique2.to_dict()
    assert SECRET not in str(exc.value)


def test_engine_target_threshold_and_create_critique_judged():
    for bad in (float("nan"), float("inf"), -1, 999, "x", True):
        engine = ReflectionEngine(target_score=bad,
                                  convergence_threshold=bad)
        assert engine.target_score == 0.8
        assert engine.convergence_threshold == 0.05
    engine = ReflectionEngine(target_score=0.9,
                              convergence_threshold=0.01)
    assert engine.target_score == 0.9
    assert engine.convergence_threshold == 0.01
    with pytest.raises(ValueError):
        engine.create_critique(999, {ACC: 0.5})
    with pytest.raises(ValueError):
        engine.create_critique(0.5, {ACC: float("inf")})
    with pytest.raises(ValueError):
        engine.create_critique(0.5, {"accuracy": 0.5})
    with pytest.raises(ValueError):
        engine.create_critique(0.5, summary=123)
    made = engine.create_critique(0.85, {ACC: 0.85}, summary="ok")
    assert made.passed is True
    assert made.scores[0].feedback.startswith("Accuracy is good")


def test_reflect_rejects_garbage_critique_fail_closed():
    engine = ReflectionEngine(max_iterations=2, target_score=0.8)

    def tampered(output, context):
        critique = _critique(0.9)
        critique.overall_score = 999
        return critique

    with pytest.raises(ValueError):
        engine.reflect(lambda ctx, critique=None: "out", tampered)
    with pytest.raises(ValueError):
        engine.reflect(lambda ctx, critique=None: "out",
                       lambda o, ctx: {"overall_score": 0.9})
    # Honest path still converges on a judged score.
    result = engine.reflect(lambda ctx, critique=None: "out",
                            lambda o, ctx: _critique(0.9))
    assert result.converged is True and result.final_score == 0.9
    assert engine.score_history() == [0.9]
    # Secret / evil output never rides the journal content.
    class Evil:
        def __str__(self):
            raise RuntimeError("hook")

    result = ReflectionEngine(max_iterations=1).reflect(
        lambda ctx, critique=None: Evil(),
        lambda o, ctx: _critique(0.5))
    assert all(SECRET not in e.content for e in result.journal)
    result = ReflectionEngine(max_iterations=1).reflect(
        lambda ctx, critique=None: SECRET,
        lambda o, ctx: _critique(0.5))
    assert all(SECRET not in e.content for e in result.journal)
    assert SECRET not in str(result.to_dict()["journal"])
