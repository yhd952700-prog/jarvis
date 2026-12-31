"""ci-check-cluster-a47: cyclic params must fail closed at once.

Probe fed cyclic/deep containers into public *_value faces from a
valid baseline: judged_verdict_params recursed on the raw presented
mapping to RecursionError, and the decision/forecast/model/series
params scans burned their whole 10k-400k node budgets
secret-scanning the same key (~0.2-0.9s) before failing closed.
Iterative scans now refuse a container already on the current
path at once (shared DAG subtrees still scan normally, failure
_clean_params path semantics); the verdict walk caps raw depth
at 64 (cleaned params are depth<=6).
"""
import time

from src.common import (
    decision_value, forecast_value, model_value, series_value,
    verdict_value,
)

FACES = [
    series_value.judged_series_params,
    decision_value.judged_decision_params,
    decision_value.judged_intel_decision_params,
    forecast_value.judged_forecast_params,
    model_value.judged_model_params,
    verdict_value.judged_verdict_params,
]


def _cyclic_dict():
    value = {}
    value["self"] = value
    return value


def _cyclic_list():
    value = []
    value.append(value)
    return {"a": value}


def _deep(depth):
    root = {}
    node = root
    for _ in range(depth):
        nxt = {}
        node["a"] = nxt
        node = nxt
    return root


def test_cyclic_params_refuse_at_once():
    for face in FACES:
        face({"a": 1})  # warm lazy imports
        for make in (_cyclic_dict, _cyclic_list):
            start = time.monotonic()
            assert face(make()) is None
            assert time.monotonic() - start < 0.2


def test_normal_and_shared_dag_params_still_pass():
    shared = {"x": 1}
    for face in FACES:
        assert face({"a": 1, "b": [1, 2]}) == {"a": 1, "b": [1, 2]}
        assert face({"p": shared, "q": shared}) == {
            "p": {"x": 1}, "q": {"x": 1}}


def test_verdict_deep_raw_params_refuse_not_crash():
    assert verdict_value.judged_verdict_params(_deep(2000)) is None
    assert verdict_value.judged_verdict_params({"a": 1}) == {"a": 1}
