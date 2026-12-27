"""aggregate-check: evaluation-aggregate contract shapes fail closed."""
from __future__ import annotations

import pytest

from src.dual_engine import evaluation_aggregate as ea

SECRET = "SECRET123"
S = {"api_key": SECRET}


def test_envelope_and_build_judged():
    assert ea.envelope_space_id(S) == ea.GLOBAL_SPACE
    assert ea.envelope_space_id("x" * 100000) == ea.GLOBAL_SPACE
    assert ea.envelope_space_id("space-1") == "space-1"
    for method, space, params in [
        (["mean"], "global_legacy", {}),
        ("evil" + str(S), "global_legacy", {}),
        ("mean", "global_legacy", "abc"),
        ("mean", "x" * 100000, {}),
        ("mean", S, {}),
    ]:
        with pytest.raises(Exception) as exc:
            ea.build_request(method, space, params)
        assert SECRET not in str(exc.value)
        assert not isinstance(exc.value, (TypeError, ValueError)) or \
            isinstance(exc.value, ea.EvaluationAggregateContractError)
    req = ea.build_request(
        "mean", "global_legacy",
        {"api_key": SECRET, "values": [{"t": "int", "v": "1"}]})
    assert SECRET not in repr(req)
    assert req["params"]["values"] == [{"t": "int", "v": "1"}]


def test_unwrap_judged():
    for resp in (["x"], {"ok": False, "error": "boom " + SECRET},
                 {"ok": False, "error": {"name": S, "message": S,
                                         "reason": S}}):
        with pytest.raises(ea.EvaluationAggregateContractError) as exc:
            ea.unwrap_response(resp)
        assert SECRET not in str(exc.value)
    with pytest.raises(ea.EvaluationAggregateRefusalError) as exc:
        ea.unwrap_response({"ok": False, "error": {
            "name": "EvaluationAggregateCoreError",
            "reason": "bad_input", "message": "refused"}})
    assert exc.value.reason == "bad_input"
    assert ea.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError("down " + SECRET)
    with pytest.raises(Exception) as exc:
        ea.EvaluationAggregateClient(boom).call(
            "mean", "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception) as exc:
        ea.EvaluationAggregateClient(None).call(
            "mean", "global_legacy", {})
    assert SECRET not in str(exc.value)

    touched = []

    class Side:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": {"value": 1}}

    for req in (["x"],
                {"space_id": S, "method": ["mean"],
                 "params": {"api_key": SECRET}},
                {"space_id": "global_legacy", "method": "mean",
                 "params": "abc"}):
        with pytest.raises(Exception) as exc:
            ea.sidecar_transport(Side())(req)
        assert SECRET not in str(exc.value)
    assert touched == []

    class SideBad:
        def call(self, *a, **k):
            return ["x"]
    with pytest.raises(Exception):
        ea.sidecar_transport(SideBad())(
            {"space_id": "global_legacy", "method": "mean",
             "params": {}})

    class SideBoom:
        def call(self, *a, **k):
            raise RuntimeError("down " + SECRET)
    with pytest.raises(Exception) as exc:
        ea.sidecar_transport(SideBoom())(
            {"space_id": "global_legacy", "method": "mean",
             "params": {}})
    assert SECRET not in str(exc.value)
    ok = ea.sidecar_transport(Side())(
        {"space_id": "global_legacy", "method": "mean", "params": {}})
    assert ok == {"ok": True, "result": {"value": 1}}


class FakeClient:
    def __init__(self, verdict):
        self.verdict = verdict
        self.calls = 0

    def call(self, *a, **k):
        self.calls += 1
        return self.verdict


def test_judge_inputs_judged(monkeypatch):
    fake = FakeClient({"value": 1.0})
    monkeypatch.setattr(ea, "default_client", lambda: fake)
    for fn in (lambda: ea.judge_mean("abc"),
               lambda: ea.judge_mean({"a": 1}),
               lambda: ea.judge_meteor("ab", ["a"], 0.9, 3, 0.5),
               lambda: ea.judge_meteor([S], ["a"], 0.9, 3, 0.5),
               lambda: ea.judge_all_metrics("abc"),
               lambda: ea.judge_all_metrics([(S, [1.0])]),
               lambda: ea.judge_all_metrics([("m", "abc")])):
        with pytest.raises(ea.EvaluationAggregateContractError) as exc:
            fn()
        assert SECRET not in str(exc.value)
    assert fake.calls == 0
    assert ea.judge_mean([1.0, 2.0]) == 1.0


def test_judge_verdict_judged(monkeypatch):
    for verdict in (["x"], {"error": S, "message": S},
                    {"value": S}, {"value": "nan"}, {"value": "1_5"},
                    {"value": " 1.5"}, {"value": True}):
        monkeypatch.setattr(ea, "default_client",
                            lambda v=verdict: FakeClient(v))
        with pytest.raises(Exception) as exc:
            ea.judge_mean([1.0])
        assert SECRET not in str(exc.value)
        assert isinstance(
            exc.value, ea.EvaluationAggregateContractError)
    monkeypatch.setattr(ea, "default_client",
                        lambda: FakeClient({"summaries": "abc"}))
    with pytest.raises(ea.EvaluationAggregateContractError):
        ea.judge_all_metrics([("m", [1.0])])
    # TS encodeFloat verdict text is the real shape
    monkeypatch.setattr(ea, "default_client",
                        lambda: FakeClient({"value": "1.5"}))
    assert ea.judge_mean([1.0]) == 1.5
    # typed verdict error still surfaces its class, no echo
    monkeypatch.setattr(ea, "default_client", lambda: FakeClient(
        {"error": "ValueError", "message": "bad operand"}))
    with pytest.raises(ValueError):
        ea.judge_mean([1.0])
