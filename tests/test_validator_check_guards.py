"""Validator-check guards (2026-12-26).

Registration: docs/VALIDATOR-CHECK-20261226.md
Scope: structured-output plan validator + apply_structured_output
(schema-check pipeline validators / tool-check not redone).
"""
import pytest

from src.ai import structured_output as so
from src.ai.providers import apply_structured_output


def _spec(**over):
    base = {"name": "调研", "capability": "network_bus",
            "inputs": {"query": "q"}, "depends_on": []}
    base.update(over)
    return base


def test_text_fields_never_repr_containers():
    for over in ({"name": ["evil"]}, {"name": True}, {"name": 1},
                 {"capability": {"x": 1}}, {"assign_to": ["a"]},
                 {"description": ["d"]}, {"name": "a\nb"},
                 {"name": "x" * 5000}):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(**over)], max_tasks=8)
    spec = so.validate_plan_payload(
        [_spec(description="line1\nline2")], max_tasks=8)[0]
    assert spec.description == "line1\nline2"


def test_depends_on_judged_and_deduped():
    for bad in ([True], [-1], [10 ** 30], [""], ["  "], [["a"]],
                ["a"] * 200):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(depends_on=bad)], max_tasks=8)
    spec = so.validate_plan_payload(
        [_spec(depends_on=[" a ", "a", 0, 0])], max_tasks=8)[0]
    assert spec.depends_on == ["a", 0]


def test_inputs_bounded_json_no_alias_nested_scope():
    for bad in ({"x": float("nan")}, {"x": float("inf")},
                {"x": b"bytes"}, {"x": {"space_id": "other"}},
                {"x": [{"tenant_id": "other"}]}):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(inputs=bad)], max_tasks=8,
                                     expected_space_id="mine")
    inp = {"x": {"y": 1, "space_id": "mine"}}
    spec = so.validate_plan_payload([_spec(inputs=inp)], max_tasks=8,
                                    expected_space_id="mine")[0]
    inp["x"]["y"] = 99
    assert spec.inputs == {"x": {"y": 1}}  # deep copy, scope stripped


def test_entry_shapes_judged():
    for kw in ({"max_tasks": "x"}, {"max_tasks": True},
               {"max_tasks": 1.9}, {"max_tasks": 0},
               {"max_tasks": 10 ** 9}):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec()], **kw)
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload([_spec(space_id="mine")], max_tasks=8,
                                 expected_space_id=["mine"])
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload(
            {"tasks": "garbage", "subtasks": [_spec()]}, max_tasks=8)
    assert so.classify_model(None) == "none"

    class FunctionModel:
        pass
    # A same-named local class must not spoof the mock label.
    assert so.classify_model(FunctionModel()) == "external:caller-supplied"


def test_apply_structured_output_strict_types():
    schema = {"properties": {"n": {"type": "integer"},
                             "x": {"type": "number"}}}
    out = apply_structured_output("openai", schema, '{"n": true, "x": 1}')
    assert "raw_response" in out and "n" not in out
    out = apply_structured_output("openai", schema, '{"n": 1, "x": NaN}')
    assert "raw_response" in out
    out = apply_structured_output("openai", schema, '{"n": 1, "x": 2.5}')
    assert out == {"n": 1, "x": 2.5}


def test_apply_structured_output_garbage_shapes():
    # Garbage schema / provider / text: honest error dict, never crash,
    # never a fake validated result.
    for args in ((["openai"], {}, "{}"),
                 ("openai", {"properties": {"n": "bogus"}}, '{"n": 1}'),
                 ("openai", {"properties": {"n": {"type": "banana"}}},
                  '{"n": 1}'),
                 ("openai", {}, ["{}"]),
                 ("openai", "garbage", "{}"),
                 ("openai", {"properties": {"n": {}}}, "[1, 2]")):
        out = apply_structured_output(*args)
        assert isinstance(out, dict) and "error" in out
    assert apply_structured_output("anthropic", {}, '{"a": 1}') == {"a": 1}
