"""reflect-check 20261228 guards: delta/entry/result judgement.

Score-check-b judged critique scores; the surrounding reflection
faces still echoed garbage: IterationDelta 999/NaN/secret,
ReflectionEntry secret id/content/metadata, future/NaN
timestamps, phase strings crashing to_dict, evil critique bool
hooks crashing, ReflectionResult 999/NaN/'yes' converged,
metadata suggestions aliasing the critique list (tamper via
journal poisoned the critique), and journal lookups running
evil __eq__ hooks / matching phase by bare string.
"""
import math
import time

import pytest

from src.ai.reasoning.reflection import (
    IterationDelta, ReflectionEngine, ReflectionEntry,
    ReflectionPhase, ReflectionResult, SelfCritique)

SECRET = "sk-" + "A" * 40


def _critique(score=0.5):
    return SelfCritique(score, [], "summary", [], [], ["fix it"])


def test_delta_judged():
    ok = IterationDelta(1, 2, 0.1, {"accuracy": 0.2}, "improved")
    assert ok.to_dict()["overall_change"] == 0.1
    assert IterationDelta(1, 2, -0.0, {}, "d").to_dict()[
        "overall_change"] == 0.0
    assert math.copysign(
        1, IterationDelta(1, 2, -0.0, {}, "d").overall_change) > 0
    for args in [
            (1, 2, 999.0, {}, "d"), (1, 2, float("nan"), {}, "d"),
            (1, 2, float("inf"), {}, "d"), (True, 2, 0.1, {}, "d"),
            (1, "2", 0.1, {}, "d"), (2, 2, 0.1, {}, "d"),
            (3, 2, 0.1, {}, "d"), (-1, 2, 0.1, {}, "d"),
            (1, 2, 0.1, {"accuracy": 999.0}, "d"),
            (1, 2, 0.1, {"bogus": 0.1}, "d"),
            (1, 2, 0.1, {SECRET: 0.1}, "d"),
            (1, 2, 0.1, {}, SECRET), (1, 2, 0.1, {}, "x" * 5000)]:
        with pytest.raises(ValueError):
            IterationDelta(*args)
    tampered = IterationDelta(1, 2, 0.1, {}, "d")
    tampered.overall_change = 999.0
    with pytest.raises(ValueError):
        tampered.to_dict()


def test_entry_judged():
    now = time.time()
    ok = ReflectionEntry("ref_abc", 1, ReflectionPhase.ACTION,
                         "content", None, {"iteration": 1}, now)
    assert ok.to_dict()["phase"] == "action"
    for kwargs in [
            dict(entry_id=SECRET), dict(entry_id=""),
            dict(entry_id="a\nb"), dict(iteration=-1),
            dict(iteration=True), dict(iteration="1"),
            dict(phase="action"), dict(content=SECRET),
            dict(content="x" * 5000),
            dict(metadata={SECRET: 1}),
            dict(metadata={"k": SECRET}),
            dict(metadata={"k": "x" * 5000}),
            dict(metadata={"k": float("nan")}),
            dict(critique="garbage"),
            dict(timestamp=float("nan")),
            dict(timestamp=float("inf")),
            dict(timestamp=-1.0),
            dict(timestamp=now + 10 * 365 * 86400)]:
        base = dict(entry_id="ref_abc", iteration=1,
                    phase=ReflectionPhase.ACTION, content="c",
                    critique=None, metadata={}, timestamp=now)
        base.update(kwargs)
        with pytest.raises(ValueError):
            ReflectionEntry(**base)

    class EvilCritique(SelfCritique):
        def __bool__(self):
            raise RuntimeError("bool hook")

    with pytest.raises(ValueError):
        ReflectionEntry("ref_abc", 1, ReflectionPhase.ACTION, "c",
                        object.__new__(EvilCritique), {}, now)
    tampered = ReflectionEntry("ref_abc", 1, ReflectionPhase.ACTION,
                               "c", None, {}, now)
    tampered.content = SECRET
    with pytest.raises(ValueError):
        tampered.to_dict()
    # Metadata lists are copies, never aliases of caller lists.
    suggestions = ["fix it"]
    entry = ReflectionEntry(
        "ref_abc", 1, ReflectionPhase.IMPROVEMENT, "c", None,
        {"suggestions": suggestions}, now)
    suggestions.append(SECRET)
    assert entry.to_dict()["metadata"]["suggestions"] == ["fix it"]


def test_result_judged():
    ok = ReflectionResult(1, "out", 0.5, [], [], True, 12.5)
    assert ok.to_dict()["final_score"] == 0.5
    for args in [
            (99999, "out", 0.5, [], [], True, 1.0),
            (True, "out", 0.5, [], [], True, 1.0),
            (1, "out", 999.0, [], [], True, 1.0),
            (1, "out", float("nan"), [], [], True, 1.0),
            (1, "out", 0.5, ["garbage"], [], True, 1.0),
            (1, "out", 0.5, [], ["garbage"], True, 1.0),
            (1, "out", 0.5, [], [], "yes", 1.0),
            (1, "out", 0.5, [], [], True, -1.0),
            (1, "out", 0.5, [], [], True, float("inf"))]:
        with pytest.raises(ValueError):
            ReflectionResult(*args)
    tampered = ReflectionResult(1, "out", 0.5, [], [], True, 1.0)
    tampered.final_score = 999.0
    with pytest.raises(ValueError):
        tampered.to_dict()
    # final_output is the caller's real output, untouched.
    payload = {"nested": [1, 2]}
    assert ReflectionResult(
        1, payload, 0.5, [], [], False, 1.0).to_dict()[
            "final_output"] is payload


def test_engine_journal_faces():
    engine = ReflectionEngine(max_iterations=5, target_score=0.99)
    result = engine.reflect(
        lambda ctx, critique=None: "out",
        lambda output, ctx: _critique(0.5), context="x")
    assert result.final_score == 0.5
    assert result.to_dict()["journal"]
    # Journal metadata no longer aliases the critique list:
    # tampering via metadata cannot poison the critique.
    improvement = [e for e in result.journal
                   if e.phase is ReflectionPhase.IMPROVEMENT][0]
    improvement.metadata["suggestions"].append(SECRET)
    observation = [e for e in result.journal
                   if e.phase is ReflectionPhase.OBSERVATION][0]
    assert observation.critique.to_dict()["suggestions"] == ["fix it"]
    with pytest.raises(ValueError):
        improvement.to_dict()

    class EvilInt(int):
        def __eq__(self, other):
            raise RuntimeError("eq hook")
        __hash__ = int.__hash__

    assert engine.journal_by_iteration(EvilInt(1)) == []
    assert engine.journal_by_iteration(True) == []
    assert engine.journal_by_iteration(1)
    assert engine.journal_by_phase("action") == []
    assert engine.journal_by_phase(ReflectionPhase.ACTION)
    assert engine.score_history()[0] == 0.5
