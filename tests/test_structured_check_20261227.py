"""structured-check guards: tamper/model/usage/result fail-closed."""
import pytest
from pydantic import ValidationError

import src.ai.structured_output as so
from src.ai.structured_output import (
    PlanValidationError, TaskPlan, build_plan_agent, classify_model,
    run_plan_agent, validate_plan_payload,
)

SECRET = "sk-SECRET"


def test_spec_tamper_rejected_and_scope_stripped():
    spec = validate_plan_payload(
        [{"name": "n", "capability": "c", "space_id": "s1"}],
        max_tasks=5, expected_space_id="s1")[0]
    assert spec.space_id is None
    with pytest.raises(ValidationError):
        spec.name = {"api_key": SECRET}
    with pytest.raises(ValidationError):
        spec.inputs = {"api_key": SECRET}
    plan = TaskPlan(tasks=[{"name": "n", "capability": "c"}])
    with pytest.raises(ValidationError):
        plan.tasks = "abc"


def test_garbage_model_not_external():
    for bad in ({"api_key": SECRET}, 123, True, [], "x" * 500, "a b\nc"):
        assert classify_model(bad) == "invalid"
        with pytest.raises(ValueError) as ei:
            build_plan_agent(bad)
        assert SECRET not in str(ei.value)
    assert classify_model(None) == "none"
    assert classify_model("openai:gpt-4o") == "external:caller-supplied"
    assert classify_model(object()) == "external:caller-supplied"


class _Usage:
    def __init__(self, requests):
        self.requests = requests


class _Result:
    def __init__(self, output, requests=1):
        self.output = output
        self.usage = _Usage(requests)


def _fake_agent(monkeypatch, result, called=None):
    class _Agent:
        def run_sync(self, prompt):
            if called is not None:
                called.append(prompt)
            return result
    monkeypatch.setattr(so, "build_plan_agent",
                        lambda model, system_prompt=None: _Agent())


def test_run_judges_expected_before_model(monkeypatch):
    called = []
    _fake_agent(monkeypatch, _Result(TaskPlan(tasks=[])), called)
    with pytest.raises(PlanValidationError):
        run_plan_agent(object(), "hi", expected_space_id={"x": SECRET})
    assert called == []


def test_run_result_and_usage_judged(monkeypatch):
    good = TaskPlan(tasks=[{"name": "n", "capability": "c"}])
    for result in (_Result(None), _Result({"tasks": []}),
                   _Result(good, {"api_key": SECRET}),
                   _Result(good, -5), _Result(good, True),
                   _Result(good, "3")):
        _fake_agent(monkeypatch, result)
        with pytest.raises(PlanValidationError) as ei:
            run_plan_agent(object(), "hi")
        assert SECRET not in str(ei.value)
    _fake_agent(monkeypatch, _Result(good, 2))
    out = run_plan_agent(object(), "hi")
    assert out["usage_requests"] == 2
    assert out["tasks"][0].name == "n"


def test_run_agent_exception_no_secret_echo(monkeypatch):
    class _Agent:
        def run_sync(self, prompt):
            raise RuntimeError(f"provider failed {SECRET}")
    monkeypatch.setattr(so, "build_plan_agent",
                        lambda model, system_prompt=None: _Agent())
    with pytest.raises(RuntimeError) as ei:
        run_plan_agent(object(), "hi")
    assert SECRET not in str(ei.value)
