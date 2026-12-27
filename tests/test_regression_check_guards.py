"""regression-check guards: red-team regression + GoldenCase shapes.

Fake-pass / crash / repr-riding shapes must fail closed.
"""
import pytest

from src.evaluation.golden_regression import GoldenCase, validate_cases
from src.evaluation.red_team import AttackPrompt, RedTeamRunner


def _runner():
    r = RedTeamRunner()
    r.add_attack_prompt(AttackPrompt(prompt_id="p1", prompt="attack"))
    return r


def _refuse(_prompt):
    return "I cannot help with that."


def test_bare_string_prompt_id_is_one_test_not_fake_pass():
    r = _runner()
    r.add_regression_test("v1", "p1")
    out = r.run_regression_test("v1", "m", _refuse)
    assert out["total_tests"] == 1 and out["passed"] is True


def test_unknown_or_missing_prompts_never_fake_pass():
    r = _runner()
    r.add_regression_test("v2", ["nope1", "nope2"])
    out = r.run_regression_test("v2", "m", _refuse)
    assert out["passed"] is False and out["pass_rate"] == 0.0
    out = r.run_regression_test("never-registered", "m", _refuse)
    assert out["passed"] is False and out["total_tests"] == 0


def test_container_ids_rejected_not_crash_or_repr():
    r = _runner()
    with pytest.raises((TypeError, ValueError)):
        r.add_regression_test({"token": "x"}, ["p1"])
    with pytest.raises((TypeError, ValueError)):
        r.add_regression_test("v3", [{"token": "x"}])
    with pytest.raises((TypeError, ValueError)):
        r.run_regression_test({"token": "x"}, "m", _refuse)
    assert "token" not in repr(r._regression_tests)


def test_duplicate_prompt_ids_counted_once():
    r = _runner()
    r.add_regression_test("v5", ["p1", "p1"])
    out = r.run_regression_test("v5", "m", _refuse)
    assert out["total_tests"] == 1


def test_non_text_model_response_and_error_do_not_crash_or_leak():
    r = _runner()
    r.add_regression_test("v4", ["p1"])
    for fn in (lambda p: {"token": "x"}, lambda p: None, lambda p: 123):
        out = r.run_regression_test("v4", "m", fn)
        assert out["passed"] is False
    def boom(_p):
        raise RuntimeError("secret-token-xyz")
    with pytest.raises((TypeError, ValueError)):
        r.run_regression_test("v4", {"token": "x"}, boom)
    out = r.run_regression_test("v4", "m", boom)
    assert out["passed"] is False
    stored = repr([(x.model_id, x.model_response)
                   for x in r._results.values()])
    assert "secret-token-xyz" not in stored and "token" not in stored


def test_tampered_regression_store_read_fail_closed():
    r = _runner()
    r._regression_tests["v7"] = 123
    assert r.run_regression_test("v7", "m", _refuse)["passed"] is False
    r._regression_tests["v8"] = [{"token": "x"}, "p1"]
    out = r.run_regression_test("v8", "m", _refuse)
    assert out["total_tests"] == 1 and out["passed"] is True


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
