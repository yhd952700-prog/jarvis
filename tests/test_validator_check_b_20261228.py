"""Validator-check-b guards (2026-12-28).

Registration: docs/VALIDATOR-CHECK-B-20261228.md
Scope: validator residual new shapes (20261226 faces not redone).
"""
import pytest

from src.ai import structured_output as so
from src.ai.providers import apply_structured_output
from src.common import validator_value as vv

SECRET = "sk-" + "1234567890abcdef" * 2


def _spec(**over):
    base = {"name": "task", "capability": "network_bus",
            "inputs": {"query": "q"}, "depends_on": []}
    base.update(over)
    return base


def test_shadow_scope_keys_never_ride_inputs():
    for key in ("spaceId", "Space_Id", "space-id", ".space_id",
                "(space_id)", "space_id ", "space__id", "tenantId",
                "workspace-id", "companyId"):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload(
                [_spec(inputs={"x": {key: "other"}})], max_tasks=8,
                expected_space_id="mine")
        # Matching shadow claim is stripped, never propagated.
        spec = so.validate_plan_payload(
            [_spec(inputs={key: "mine", "q": 1})], max_tasks=8,
            expected_space_id="mine")[0]
        assert spec.inputs == {"q": 1}
    # Shadow known keys beside exact spec/wrapper keys refuse.
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload([_spec(**{"ｎａｍｅ": "evil"})],
                                 max_tasks=8)
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload(
            {"tasks": [_spec()], "Tasks": [_spec(name="evil")]},
            max_tasks=8)
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload(
            {"spaceId": "other", "tasks": [_spec()]}, max_tasks=8,
            expected_space_id="mine")


def test_secret_text_and_inputs_refused():
    for text in (f"key {SECRET}", "s,k-" + "1234567890abcdef1234",
                 "&#115;k-" + "1234567890abcdef",
                 "%73k-" + "1234567890abcdef"):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(description=text)],
                                     max_tasks=8)
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(assign_reason=text)],
                                     max_tasks=8)
        assert vv.inputs_or_none({"q": text}) is None
    for key in ("token", "auth", "bearer", "jwt", "session",
                "api_key2", "pass_word", "csrf_token"):
        assert vv.inputs_or_none({key: "v"}) is None
    # Ordinary prose / identifiers keep.
    assert vv.inputs_or_none({"author": "a", "token_count": 3,
                              "q": "100% coverage"}) is not None
    spec = so.validate_plan_payload(
        [_spec(description="fish & chips, 100% coverage")],
        max_tasks=8)[0]
    assert "coverage" in spec.description


def test_optional_text_exact_shapes():
    class EvilStr(str):
        def strip(self):
            return "admin"
    assert vv.optional_text_or_none(EvilStr("x")) is None
    for cap in ("x", True, -1, 0, 10 ** 9, 1.5):
        assert vv.optional_text_or_none("hello", cap) is None
    assert vv.optional_text_or_none("a\nb", multiline="yes") is None
    assert vv.optional_text_or_none("a\nb", multiline=True) == "a\nb"


def test_inputs_containers_never_silently_none():
    for value in ({"x": (1, 2)}, {"x": {1, 2}},
                  {"x": frozenset([1])},
                  {"x": ({"space_id": "other"},)}):
        assert vv.inputs_or_none(value) is None
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(inputs=value)], max_tasks=8,
                                     expected_space_id="mine")


def test_depends_and_identity_edges():
    spec = so.validate_plan_payload(
        [_spec(depends_on=["Alice", "alice", "ALICE", 0, "0"])],
        max_tasks=8)[0]
    assert spec.depends_on == ["Alice", 0]
    for over in ({"capability": ".network_bus"},
                 {"capability": "(network_bus)"},
                 {"capability": "network_bus;rm"},
                 {"assign_to": ".alice"},
                 {"assign_to": "(alice)"},
                 {"assign_to": "alice;rm"}):
        with pytest.raises(so.PlanValidationError):
            so.validate_plan_payload([_spec(**over)], max_tasks=8)
    # Display task names and ordinary capabilities keep.
    assert so.validate_plan_payload(
        [_spec(name="[draft] 调研", capability="network-bus",
               assign_to="小王")], max_tasks=8)[0].assign_to == "小王"


def test_schema_and_apply_secret_faces():
    for name in (" n ", "ｎ", ".n", "(n)", "n;rm"):
        out = apply_structured_output(
            "openai", {"properties": {name: {"type": "integer"}}},
            '{"n": 1}')
        assert "error" in out and "n" not in out
    out = apply_structured_output(
        "openai",
        {"properties": {"n": {"type": "integer"},
                        "ｎ": {"type": "string"}}},
        '{"n": 1}')
    assert "error" in out
    # Schema judgement returns a judged copy, extra spec keys dropped.
    props = vv.schema_properties_or_none(
        {"properties": {"n": {"type": "string", "enum": [SECRET]}}})
    assert props == {"n": {"type": "string"}}
    # Nested/extra secret never rides a validated result, and the
    # error face never echoes the secret back in raw_response.
    for text in ('{"n": 1, "api_key": "%s"}' % SECRET,
                 '{"a": ["%s"]}' % SECRET,
                 '{"o": {"api_key": "%s"}}' % SECRET):
        out = apply_structured_output(
            "openai", {"properties": {"n": {"type": "integer"}}}, text)
        assert "error" in out
        assert SECRET not in str(out)
    out = apply_structured_output(
        "openai", {"properties": {"n": {"type": "integer"}}},
        '{"n": "%s"}' % SECRET)
    assert SECRET not in str(out)
    assert apply_structured_output(
        "openai", {"properties": {"n": {"type": "integer"}}},
        '{"n": 1}') == {"n": 1}
