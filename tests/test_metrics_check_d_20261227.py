"""metrics-check-d 20261227 guards: verdict backfill shapes for
agreement / evaluation / system metric consumers."""
from __future__ import annotations

import pytest

import src.common.system_metrics as sm
import src.dual_engine.agreement_metrics as am
import src.dual_engine.evaluation_metrics as em
import src.dual_engine.system_metrics_judgement as sj
from src.evaluation import human_eval as he
from src.evaluation import metrics as m

SECRET = {"token": "SECRET123"}


class _Fake:
    def __init__(self, result):
        self.result = result

    def call(self, method, space, params):
        return self.result


def _agreement(monkeypatch, result):
    monkeypatch.setattr(am, "default_client", lambda: _Fake(result))


def _evaluation(monkeypatch, result):
    monkeypatch.setattr(em, "default_client", lambda: _Fake(result))


def test_agreement_value_verdict_judged(monkeypatch):
    _agreement(monkeypatch, {"value": 0.5})
    assert he.cohens_kappa(["a"], ["a"]) == 0.5
    _agreement(monkeypatch, {"value": -2.5})
    assert he.krippendorffs_alpha([[1.0]]) == -2.5
    for bad in ({"value": "0.5"}, {"value": 999}, {"value": float("nan")},
                {"value": True}, {"value": SECRET}, "garbage",
                {"value": 0.5, "extra": SECRET}, {}):
        _agreement(monkeypatch, bad)
        with pytest.raises(RuntimeError) as exc:
            he.cohens_kappa(["a"], ["a"])
        assert "SECRET123" not in str(exc.value)
    _agreement(monkeypatch, {"value": 1.5})
    with pytest.raises(RuntimeError):
        he.krippendorffs_alpha([[1.0]])


def test_majority_vote_verdict_judged(monkeypatch):
    _agreement(monkeypatch, {"code": 1, "confidence": 0.5})
    assert he.majority_vote(["a", "b"]) == ("b", 0.5)
    _agreement(monkeypatch, {"code": -1, "confidence": 0})
    assert he.majority_vote([]) == (None, 0.0)
    for bad in ({"code": 999, "confidence": 0.5},
                {"code": -5, "confidence": 0.5},
                {"code": True, "confidence": 0.5},
                {"code": "0", "confidence": 0.5},
                {"code": 0, "confidence": 2},
                {"code": 0, "confidence": "0.5"},
                {"code": 0, "confidence": float("inf")},
                {"code": -1, "confidence": 0.5},
                {"code": 0, "confidence": 0.5, "extra": SECRET}):
        _agreement(monkeypatch, bad)
        with pytest.raises(RuntimeError) as exc:
            he.majority_vote(["a", "b"])
        assert "SECRET123" not in str(exc.value)


def test_evaluation_value_verdict_judged(monkeypatch):
    _evaluation(monkeypatch, {"value": 0.25})
    assert m.pass_at_k(10, 5, 1) == 0.25
    _evaluation(monkeypatch, {"precision": 0.5, "recall": 0.25, "f1": 1 / 3})
    assert m.precision_recall_f1([1], [1]) == {
        "precision": 0.5, "recall": 0.25, "f1": 1 / 3}
    for bad in ({"value": 999}, {"value": "0.5"}, {"value": float("nan")},
                {"value": True}, {"value": SECRET}, "garbage", {}):
        _evaluation(monkeypatch, bad)
        with pytest.raises(RuntimeError) as exc:
            m.pass_at_k(10, 5, 1)
        assert "SECRET123" not in str(exc.value)
    for bad in ({"precision": 2, "recall": 0.5, "f1": 0.5},
                {"precision": 0.5, "recall": -1, "f1": 0.5},
                {"precision": 0.5, "recall": 0.5, "f1": "x"},
                {"precision": 0.5, "recall": 0.5},
                {"precision": 0.5, "recall": 0.5, "f1": 0.5,
                 "extra": SECRET}):
        _evaluation(monkeypatch, bad)
        with pytest.raises(RuntimeError) as exc:
            m.precision_recall_f1([1], [1])
        assert "SECRET123" not in str(exc.value)


def test_system_verdict_backfill_judged(monkeypatch):
    monkeypatch.setattr(sj, "judge", lambda *a, **k: {
        "action": "ok", "clamped": False})
    assert sm._percent(50.0, "cpu_percent") == 50.0
    monkeypatch.setattr(sj, "judge", lambda *a, **k: {
        "action": "ok", "clamped": True})
    assert sm._percent(150.0, "cpu_percent") == 100.0
    for bad in ({"action": "ok", "clamped": "false"},
                {"action": "ok", "clamped": 1},
                {"action": "ok", "clamped": True},
                {"action": "ok"},
                {"action": "raise", "source": SECRET},
                {"action": "raise", "source": "nope"},
                "garbage", {"action": SECRET}):
        monkeypatch.setattr(sj, "judge", lambda *a, v=bad, **k: v)
        with pytest.raises((TypeError, RuntimeError)) as exc:
            sm._percent(50.0, "cpu_percent")
        assert "SECRET123" not in str(exc.value)
