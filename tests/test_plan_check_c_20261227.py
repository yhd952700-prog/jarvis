"""plan-check-c: structured-output plan residual faces."""
import pytest

from src.ai.structured_output import (
    PlanValidationError,
    TaskPlan,
    build_plan_agent,
    validate_plan_payload,
)

BASE = [{"name": "a", "capability": "x"}]


def test_wrapper_scope_claim_judged():
    with pytest.raises(PlanValidationError):
        validate_plan_payload(
            {"tasks": BASE, "space_id": "evil"},
            max_tasks=5, expected_space_id="s1")
    with pytest.raises(PlanValidationError):
        validate_plan_payload(
            {"tasks": BASE, "tenant_id": {"k": "sk-secret"}},
            max_tasks=5, expected_space_id="s1")
    ok = validate_plan_payload(
        {"tasks": BASE, "space_id": "s1"},
        max_tasks=5, expected_space_id="s1")
    assert [t.name for t in ok] == ["a"]


def test_evil_containers_fail_closed_no_echo():
    class EvilDict(dict):
        def __contains__(self, k):
            raise RuntimeError("sk-secret boom")

    class EvilList(list):
        def __getitem__(self, s):
            raise RuntimeError("sk-secret boom")

    for payload in (EvilDict(tasks=BASE), EvilList(BASE)):
        with pytest.raises(PlanValidationError) as exc:
            validate_plan_payload(payload, max_tasks=5)
        assert "sk-secret" not in str(exc.value)


def test_inputs_secret_keys_refused():
    for inputs in ({"api_key": "sk-secret"},
                   {"nested": {"password": "pw"}},
                   {"items": [{"access_token": "t"}]}):
        with pytest.raises(PlanValidationError) as exc:
            validate_plan_payload(
                [{"name": "a", "capability": "x", "inputs": inputs}],
                max_tasks=5)
        assert "sk-secret" not in str(exc.value)
    ok = validate_plan_payload(
        [{"name": "a", "capability": "x",
          "inputs": {"token_count": 3, "path": "f"}}], max_tasks=5)
    assert ok[0].inputs == {"token_count": 3, "path": "f"}


def test_taskplan_bounded():
    with pytest.raises(Exception):
        TaskPlan(tasks=[{"name": "a", "capability": "x"}] * 1001)
    assert len(TaskPlan(tasks=BASE).tasks) == 1


def test_agent_prompt_judged():
    for prompt in ({"x": "sk-secret"}, "y" * 100000, "a\x00b"):
        with pytest.raises((ValueError, PlanValidationError)) as exc:
            build_plan_agent(object(), system_prompt=prompt)
        assert "sk-secret" not in str(exc.value)
