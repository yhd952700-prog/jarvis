"""Critique residual guards (critique-check-b 20261228).

Critique/reflect judged scores and secret text; residuals:
whitespace-only critique text read as a verdict, the same
text listed as strength+weakness+suggestion, unbounded known
dimension/phase sets, journal entries at epoch/iteration 0
with metadata contradicting their critique, and result
evidence (journal/improvements) contradicting the headline
iterations/final_score it was attached to.
"""
import pytest

from src.ai.reasoning.reflection import (
    CritiqueDimension, CritiqueScore, IterationDelta,
    ReflectionEngine, ReflectionEntry, ReflectionPhase,
    ReflectionResult, SelfCritique)
from src.common.score_value import critique_fields_judged


def _critique(overall=0.5, strengths=None, weaknesses=None,
              suggestions=None, summary="s"):
    return SelfCritique(
        overall_score=overall,
        scores=[CritiqueScore(CritiqueDimension.ACCURACY,
                              overall, "ok")],
        summary=summary, strengths=strengths or [],
        weaknesses=weaknesses or [],
        suggestions=suggestions or [])


def test_whitespace_only_critique_text_refuses():
    for blank in (" ", "  \n\t ", "\n\n"):
        with pytest.raises(ValueError):
            _critique(summary=blank)
        with pytest.raises(ValueError):
            _critique(strengths=[blank])
        with pytest.raises(ValueError):
            CritiqueScore(CritiqueDimension.ACCURACY, 0.5, blank)
        with pytest.raises(ValueError):
            ReflectionEntry("e1", 1, ReflectionPhase.ACTION, blank)
        with pytest.raises(ValueError):
            IterationDelta(1, 2, 0.1, {}, blank)
    # Empty summary/feedback and real prose stay legitimate.
    assert _critique(summary="").summary == ""
    assert CritiqueScore(
        CritiqueDimension.ACCURACY, 0.5, "").feedback == ""
    assert _critique(summary="café 好").summary == "café 好"


def test_same_text_across_critique_lists_refuses():
    with pytest.raises(ValueError):
        _critique(strengths=["good"], weaknesses=["GOOD"])
    with pytest.raises(ValueError):
        _critique(strengths=["good"],
                  suggestions=["\uff47\uff4f\uff4f\uff44"])
    ok = _critique(strengths=["good"], weaknesses=["slow"],
                   suggestions=["speed up"])
    assert ok.strengths == ["good"]


def test_known_dimension_and_phase_sets_bounded():
    base = (0.5, [("accuracy", 0.5, "ok")], "s", [], [], [])
    assert critique_fields_judged(
        *base, {"accuracy"}) is not None
    for known in (["accuracy"] + [f"d{i}" for i in range(1000)],
                  ["accuracy", "x" * 100000],
                  [" "],
                  ["accuracy", "accuracy "]):
        assert critique_fields_judged(*base, known) is None


def test_entry_epoch_iteration_and_metadata_contradiction():
    with pytest.raises(ValueError):  # epoch placeholder stamp
        ReflectionEntry("e1", 1, ReflectionPhase.ACTION, "x",
                        timestamp=0)
    with pytest.raises(ValueError):  # iterations start at 1
        ReflectionEntry("e1", 0, ReflectionPhase.ACTION, "x")
    with pytest.raises(ValueError):  # metadata score != critique
        ReflectionEntry(
            "e1", 1, ReflectionPhase.OBSERVATION, "x",
            critique=_critique(0.5), metadata={"score": 0.99})
    with pytest.raises(ValueError):  # metadata iteration != entry
        ReflectionEntry("e1", 1, ReflectionPhase.ACTION, "x",
                        metadata={"iteration": 99})
    ok = ReflectionEntry(
        "e1", 1, ReflectionPhase.OBSERVATION, "x",
        critique=_critique(0.5),
        metadata={"score": 0.5, "iteration": 1})
    assert ok.to_dict()["metadata"]["score"] == 0.5


def _journal():
    return [
        ReflectionEntry("a", 1, ReflectionPhase.ACTION, "out"),
        ReflectionEntry("b", 1, ReflectionPhase.OBSERVATION, "x",
                        critique=_critique(0.1)),
        ReflectionEntry("c", 2, ReflectionPhase.ACTION, "out2"),
        ReflectionEntry("d", 2, ReflectionPhase.OBSERVATION, "y",
                        critique=_critique(0.2)),
    ]


def test_result_evidence_must_match_headline():
    delta = IterationDelta(1, 2, 0.1, {"accuracy": 0.1}, "up")
    ok = ReflectionResult(2, "out", 0.2, [delta], _journal(),
                          False, 1.0)
    assert ok.to_dict()["final_score"] == 0.2
    # Empty-journal summary contract stays (reflect-check).
    assert ReflectionResult(
        1, "out", 0.5, [], [], True, 1.0).final_score == 0.5
    bad = [
        # final_score contradicts last journal critique
        (2, "out", 0.99, [delta], _journal(), True, 1.0),
        # iterations contradicts ACTION count in journal
        (9999, "out", 0.2, [delta], _journal(), False, 1.0),
        # improvement contradicts journal scores
        (2, "out", 0.2,
         [IterationDelta(1, 2, 0.9, {"accuracy": 0.9}, "huge")],
         _journal(), False, 1.0),
        # duplicate journal entry ids
        (2, "out", 0.2, [delta],
         _journal() + [_journal()[0]], False, 1.0),
        # duplicate phase verdict in one iteration
        (2, "out", 0.2, [delta],
         _journal() + [ReflectionEntry(
             "e", 2, ReflectionPhase.OBSERVATION, "y",
             critique=_critique(0.2))], False, 1.0),
        # duplicate improvement span
        (2, "out", 0.2, [delta, delta], _journal(), False, 1.0),
        # journal iterations go backwards
        (2, "out", 0.2, [delta],
         list(reversed(_journal())), False, 1.0),
    ]
    for args in bad:
        with pytest.raises(ValueError):
            ReflectionResult(*args)
    # Real engine run (incl. initial_output) stays legitimate.
    engine = ReflectionEngine(max_iterations=2, target_score=0.99,
                              convergence_threshold=0.0)
    result = engine.reflect(
        lambda ctx, critique=None: "out",
        lambda out, ctx: _critique(0.5),
        initial_output="seed")
    assert result.to_dict()["final_score"] == 0.5
