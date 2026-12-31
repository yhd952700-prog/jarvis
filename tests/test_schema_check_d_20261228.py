"""Schema residual guards (schema-check d 20261228).

Registration: docs/SCHEMA-CHECK-D-20261228.md
"""
import math

from src.common import schema_value as s

SPLIT = "s,k-" + "a" * 30
ENCODED = "&#115;k-" + "a" * 30
PERCENT = "%73k-" + "a" * 30


def test_shadow_keyword_keys_never_silently_drop_constraints():
    for key in ("ｔｙｐｅ", "Type", "type ", "additionalproperties",
                "additional_properties", "max_length", "max-length",
                "ｒｅｑｕｉｒｅｄ", "$ｒｅｆ", "typ&#101;", "%74ype",
                "tуpe", "$ref ", "＄ref", "ref"):
        assert s.json_schema_or_none({key: "integer"}) is None, key
    # nested subschema position too, and beside the exact key
    assert s.json_schema_or_none({"properties": {
        "a": {"ｔｙｐｅ": "integer"}}}) is None
    assert s.json_schema_or_none(
        {"type": "string", "ｔｙｐｅ": "integer"}) is None
    assert s.json_schema_or_none({"allOf": [{"Type": "integer"}]}) is None
    # property names and data keys are not keywords: they keep
    assert s.json_schema_or_none({"type": "object", "properties": {
        "Type": {"type": "integer"},
        "max_length": {"type": "string"}},
        "additionalProperties": False}) is not None
    assert s.json_schema_or_none(
        {"default": {"Type": 1, "max_length": 2}}) is not None
    assert s.json_schema_or_none(
        {"const": {"ｔｙｐｅ": "integer"}}) is not None
    assert s.json_schema_or_none({"x-custom": 1}) is not None


def test_garbage_keyword_values_never_fail_open():
    for bad in ({"properties": []}, {"properties": "x"},
                {"additionalProperties": "false"},
                {"additionalProperties": "true"},
                {"additionalProperties": []},
                {"unevaluatedProperties": "false"},
                {"allOf": []}, {"allOf": {}}, {"anyOf": "x"},
                {"exclusiveMinimum": True, "minimum": 5},
                {"exclusiveMaximum": False, "maximum": 5},
                {"minimum": True}, {"multipleOf": 0},
                {"multipleOf": True},
                {"type": ["string", 123]}, {"type": "Integer"},
                {"type": " integer "}, {"type": []},
                {"type": ["string", "string"]},
                {"enum": "abc"}, {"enum": []},
                {"required": "a"}, {"required": [123]},
                {"required": ["a", "a"]},
                {"maxLength": "3"}, {"maxLength": True},
                {"maxLength": -1}, {"minItems": 1.5},
                {"pattern": "["}, {"pattern": 123},
                {"uniqueItems": "false"}, {"readOnly": "false"},
                {"items": "integer"}, {"items": []},
                {"contains": []}, {"not": "x"},
                {"patternProperties": {"[": {"type": "integer"}}},
                {"dependentRequired": {"a": "b"}},
                {"$defs": []}, {"$anchor": 123}):
        assert s.json_schema_or_none(bad) is None, bad
    # sane keyword shapes still pass, bool subschemas included
    assert s.json_schema_or_none({
        "type": ["string", "null"], "maxLength": 5,
        "additionalProperties": False,
        "properties": {"a": {"type": "integer"}},
        "required": ["a"], "exclusiveMinimum": 5,
        "allOf": [{"type": "object"}],
        "items": {"type": "string"}}) is not None
    assert s.json_schema_or_none(
        {"additionalProperties": True}) is not None
    assert s.json_schema_or_none(
        {"type": "object", "properties": {
            "api_key": {"type": "string"}}}) is not None


def test_split_encoded_secret_never_rides():
    for text in (SPLIT, ENCODED, PERCENT):
        assert s.json_schema_or_none({"const": text}) is None
        assert s.json_schema_or_none({"title": text}) is None
        assert s.schema_fields_or_none(
            {"fields": {"a": {"enum": [text]}}}) is None
        assert s.pattern_or_none(text) is None
        assert s.openapi_paths_or_none({"paths": {
            "/a": {"get": {"operationId": text}}}}) is None
    # ordinary prose keeps
    assert s.json_schema_or_none(
        {"description": "100% coverage"}) is not None
    assert s.json_schema_or_none(
        {"description": "fish & chips"}) is not None


def test_openapi_encoded_traversal_and_shadow_duplicate_paths():
    for path in ("/%2e%2e/admin", "/users/%2fadmin",
                 "/users/%5cadmin",
                 "/users`tick", "/users|pipe", "/users^caret"):
        assert s.openapi_paths_or_none(
            {"paths": {path: {"get": {"operationId": "x"}}}}) is None, path
    # percent/fullwidth spelling beside the exact route is one route
    assert s.openapi_paths_or_none({"paths": {
        "/users": {"get": {"operationId": "a"}},
        "/%75sers": {"get": {"operationId": "b"}}}}) is None
    assert s.openapi_paths_or_none({"paths": {
        "/users": {"get": {"operationId": "a"}},
        "/ｕｓｅｒｓ": {"get": {"operationId": "b"}}}}) is None
    # shadow operationId beside the exact one is one operation
    assert s.openapi_paths_or_none({"paths": {
        "/a": {"get": {"operationId": "getUser"}},
        "/b": {"get": {"operationId": "get-user"}}}}) is None
    assert s.openapi_paths_or_none({"paths": {
        "/a": {"get": {"operationId": "getUser "}}}}) is None
    # equivalent template, same method: one route, two spellings
    assert s.openapi_paths_or_none({"paths": {
        "/users/{id}": {"get": {"operationId": "a"}},
        "/users/{userId}": {"get": {"operationId": "b"}}}}) is None
    # sane paths keep, unicode/encoded space included; equivalent
    # template under a different method is a different operation
    assert s.openapi_paths_or_none({"paths": {
        "/café": {"get": {"operationId": "getCafe"}},
        "/users%20x": {"get": {"operationId": "getSpace"}},
        "/users/{id}": {"get": {"operationId": "getUser"}},
        "/users/{userId}": {"post": {"operationId": "makeUser"}}}}
    ) is not None


def test_negative_zero_canonical_in_judged_copies():
    assert math.copysign(1, s.finite_or_none(-0.0)) == 1
    lo, _hi = s.range_pair_or_none((-0.0, 1))
    assert math.copysign(1, lo) == 1
    judged = s.json_schema_or_none({"minimum": -0.0, "const": -0.0})
    assert math.copysign(1, judged["minimum"]) == 1
    assert math.copysign(1, judged["const"]) == 1
    fields = s.schema_fields_or_none(
        {"fields": {"a": {"min": -0.0, "enum": [-0.0]}}})
    assert math.copysign(1, fields["a"]["min"]) == 1
    assert math.copysign(1, fields["a"]["enum"][0]) == 1
