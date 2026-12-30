"""regression-check guards: GoldenCase shapes.

Fake-pass / crash / repr-riding shapes must fail closed.
"""
import pytest

from src.evaluation.golden_regression import GoldenCase, validate_cases


def test_golden_case_garbage_rejected():
    base = dict(id="c1", category="trade", prompt="p", metric="equals",
                reference="30")
    GoldenCase(**base)
    for bad in (dict(id={"token": "x"}), dict(category=["c"]),
                dict(prompt={"p": 1}), dict(metric=["equals"]),
                dict(reference={"r": 1}), dict(regex={"r": 1}),
                dict(weight=float("nan")), dict(weight=-1),
                dict(weight=True), dict(must_pass="false"),
                dict(threshold="x"), dict(threshold=2)):
        with pytest.raises((TypeError, ValueError)):
            GoldenCase(**{**base, **bad})


def test_validate_cases_duck_garbage_rejected_before_core():
    class Duck:
        id = {"token": "x"}
        category = "trade"
        prompt = "p"
        metric = "equals"
        reference = "30"
        regex = None
        weight = 1.0
        must_pass = "false"
        threshold = 1.0
    with pytest.raises((TypeError, ValueError)):
        validate_cases([Duck()] * 8)
