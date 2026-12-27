"""Schema shape judgement guards (schema-check 20261226).

Registration: docs/SCHEMA-CHECK-20261226.md
"""
import math

import pytest

from src.integrations.hermes.arg_coercion import coerce_tool_args
from src.pipelines.base import PipelineContext
from src.pipelines.validation import (
    RangeValidator, RegexValidator, RequiredFieldsValidator,
    SchemaValidator, TypeValidator, UniqueValidator, ValidationReport)


def _errors(validator, records):
    report = ValidationReport()
    validator.validate(records, report)
    return report


def test_schema_unknown_type_bool_and_nan_never_pass():
    with pytest.raises(ValueError):  # unknown type never validates all
        SchemaValidator({"fields": {"a": {"type": "banana"}}})
    assert _errors(SchemaValidator(
        {"fields": {"a": {"type": "int"}}}), [{"a": True}]).error_count == 1
    assert _errors(SchemaValidator(
        {"fields": {"a": {"type": "number"}}}), [{"a": True}]).error_count == 1
    assert _errors(SchemaValidator(
        {"fields": {"a": {"type": "float", "min": 0, "max": 10}}}),
        [{"a": float("nan")}]).error_count >= 1
    assert _errors(SchemaValidator(
        {"fields": {"a": {"type": "int"}}}), [{"a": 3}]).error_count == 0


def test_schema_garbage_shape_rejected_at_construction():
    for bad in ("x", {"fields": "ab"}, {"fields": {"a": "str"}},
                {"fields": {"a": {"type": ["str"]}}},
                {"fields": {"a": {"type": "str", "pattern": 123}}},
                {"fields": {"a": {"type": "str", "pattern": "["}}},
                {"fields": {"a": {"type": "int", "min": "5"}}},
                {"fields": {"a": {"type": "int", "min": float("nan")}}},
                {"fields": {"a": {"type": "int", "min": 10, "max": 5}}},
                {"fields": {"a": {"type": "str", "min_length": -1}}},
                {"fields": {"a": {"type": "str", "min_length": 5,
                                  "max_length": 2}}},
                {"fields": {"a": {"enum": "admin"}}},
                {"fields": {"a": {"enum": []}}},
                {"fields": {"a": {"required": "false"}}}):
        with pytest.raises(ValueError):
            SchemaValidator(bad)


def test_schema_enum_strict_and_live_alias_dead():
    v = SchemaValidator({"fields": {"a": {"enum": [1, "x"]}}})
    assert _errors(v, [{"a": True}]).error_count == 1
    assert _errors(v, [{"a": 1}]).error_count == 0
    schema = {"fields": {"a": {"type": "str"}}}
    v = SchemaValidator(schema)
    schema["fields"]["a"]["type"] = "int"
    assert _errors(v, [{"a": "x"}]).error_count == 0
    # non-dict record is an error, never a crash / pass
    assert _errors(v, ["x"]).error_count == 1
    assert _errors(v, [{"a": "x"}]).error_count == 0


def test_sibling_flags_bare_string_and_type_judgement():
    # bare string is one field, never its characters
    assert _errors(RequiredFieldsValidator("name"),
                   [{"name": "x"}]).error_count == 0
    assert _errors(RequiredFieldsValidator("name"),
                   [{}]).error_count == 1
    with pytest.raises(ValueError):
        RequiredFieldsValidator(["a"], allow_empty_string="false")
    with pytest.raises(ValueError):
        TypeValidator({"a": "int"})
    with pytest.raises(ValueError):
        TypeValidator({"a": int}, allow_null="false")
    assert _errors(TypeValidator({"a": int}),
                   [{"a": True}]).error_count == 1
    assert _errors(TypeValidator({"a": bool}),
                   [{"a": True}]).error_count == 0
    with pytest.raises(ValueError):
        RequiredFieldsValidator(["a"], fail_on_error="false")


def test_range_regex_unique_judgement():
    assert _errors(RangeValidator({"a": (0, 10)}),
                   [{"a": float("nan")}]).error_count >= 1
    assert _errors(RangeValidator({"a": (0, 10)}),
                   [{"a": True}]).error_count >= 1
    assert _errors(RangeValidator({"a": (0, 10)}),
                   [{"a": "5"}]).error_count >= 1
    assert _errors(RangeValidator({"a": (0, 10)}),
                   [{"a": 10 ** 400}]).error_count >= 1
    with pytest.raises(ValueError):
        RangeValidator({"a": (float("nan"), 10)})
    with pytest.raises(ValueError):
        RangeValidator({"a": (0, 10)}, inclusive_min="false")
    with pytest.raises(ValueError):
        RegexValidator({"a": 123})
    with pytest.raises(ValueError):
        RegexValidator({"a": "["})
    # unhashable values compare by value; missing is not a duplicate;
    # 1 and True are different values
    assert _errors(UniqueValidator("a"),
                   [{"a": [1]}, {"a": [1]}]).error_count == 1
    assert _errors(UniqueValidator("a"), [{}, {}]).error_count == 0
    assert _errors(UniqueValidator("a"),
                   [{"a": 1}, {"a": True}]).error_count == 0
    with pytest.raises(ValueError):
        UniqueValidator(123)


def test_process_and_report_shape():
    v = RequiredFieldsValidator(["a"])
    with pytest.raises(ValueError):
        v.process({"a": 1}, PipelineContext())
    with pytest.raises(ValueError):
        ValidationReport().merge("x")
    report = ValidationReport()
    other = ValidationReport()
    other.add_error("f", "m", record_index=0)
    report.merge(other)
    other.errors.clear()
    assert report.error_count == 1  # merged copy, not live alias


def test_arg_coercion_cycle_underscore_nan_alias():
    spec = {"anyOf": []}
    spec["anyOf"].append(spec)
    out = coerce_tool_args({"properties": {"a": spec}}, {"a": "1"})
    assert out == {"a": "1"}  # cyclic schema: no crash, no reinterpret
    assert coerce_tool_args(
        {"properties": {"a": {"type": "number"}}},
        {"a": "1_000"}) == {"a": "1_000"}
    out = coerce_tool_args(
        {"properties": {"a": {"type": "array"}}}, {"a": "[NaN]"})
    # never repaired into a NaN float (bare-scalar wrap keeps the string)
    assert out == {"a": ["[NaN]"]}
    args = {"a": {"x": [1]}}
    out = coerce_tool_args({"properties": {}}, args)
    out["a"]["x"].append(2)
    assert args == {"a": {"x": [1]}}  # deep copy, input never aliased
    assert math.isfinite(coerce_tool_args(
        {"properties": {"a": {"type": "number"}}}, {"a": "1.5"})["a"])


def test_protocol_validate_garbage_schema_fail_closed_no_leak():
    from src.dual_engine.protocol import SidecarError, validate
    cyclic = {}
    cyclic["self"] = cyclic
    for bad in ("object", [], None, True, cyclic,
                {"type": "string", "pattern": "["},
                {"$ref": "#/nope"},
                {"$ref": "https://example.com/x.json"},
                {"type": "number", "minimum": "5"},
                {"type": "number", "maximum": float("nan")},
                {"type": "object", "properties": []}):
        with pytest.raises(SidecarError):
            validate(bad, {})
    with pytest.raises(SidecarError):  # NaN is never a JSON number
        validate({"type": "number"}, float("nan"))
    with pytest.raises(SidecarError):
        validate({"type": "number"}, float("inf"))
    validate({"type": "number", "maximum": 5}, 3)  # sane still passes
    # payload field names never ride into the error text
    with pytest.raises(SidecarError) as exc:
        validate({"type": "object", "properties": {},
                  "additionalProperties": False},
                 {"secret_token_value_xyz": 1})
    assert "secret_token_value_xyz" not in str(exc.value)
    with pytest.raises(SidecarError) as exc:  # container path no repr
        validate({"type": "string"}, 1, path=["x"])
    assert "['x']" not in str(exc.value)


def test_protocol_method_schema_alias_and_garbage_method():
    from src.dual_engine.protocol import (
        METHOD_SCHEMAS, SidecarError, build_request, method_schema)
    name = next(iter(METHOD_SCHEMAS))
    schema = method_schema(name)
    schema["__pwned__"] = True
    assert "__pwned__" not in METHOD_SCHEMAS[name]
    for bad in (["x"], None, 123, "x" * 5000):
        with pytest.raises(SidecarError):
            method_schema(bad)
    for bad_token in (None, "", ["x"]):
        with pytest.raises(SidecarError):
            build_request(name, {}, bad_token)


def test_openapi_client_garbage_spec_fail_closed_no_crash_leak():
    from src.common.backend_suggest_a import generate_ts_client
    for bad in ("x", [], None,
                {"openapi": "3.0", "paths": []},
                {"openapi": "3.0", "paths": {"/a": "junk"}},
                {"openapi": "3.0", "paths": {1: {"get": {}}}},
                {"openapi": "3.0", "paths": {
                    "/a": {"get": {"operationId": ["x"]}}}}):
        with pytest.raises(ValueError):
            generate_ts_client(bad)
    out = generate_ts_client({"openapi": "3.0", "paths": {
        "/a": {"get": {"operationId": "getA"}}}})
    assert "getA" in out
