"""Schema shape judgement guards (schema-check 20261226).

Registration: docs/SCHEMA-CHECK-20261226.md
"""
import math

import pytest

from src.integrations.hermes.arg_coercion import coerce_tool_args
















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
