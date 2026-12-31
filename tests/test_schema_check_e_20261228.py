"""Schema residual guards (schema-check e 20261228).

Registration: docs/SCHEMA-CHECK-E-20261228.md
"""
from src.common import schema_value as s


def test_ref_anchor_id_schema_format_vocabulary_judged():
    for bad in ({"$ref": ""}, {"$ref": "file:///etc/passwd"},
                {"$ref": "javascript:alert(1)"},
                {"$ref": "http://evil.example/schema.json"},
                {"$ref": "../secret.json"},
                {"$ref": "#/%2e%2e/secret"},
                {"$ref": "#/$defs/a b"},
                {"$dynamicRef": "http://evil.example/x"},
                {"$id": "javascript:evil", "type": "string"},
                {"$id": "https://user:pass@example.com/x.json"},
                {"$schema": "not a uri", "type": "string"},
                {"$anchor": "a b;c", "type": "string"},
                {"$defs": {"a": {"$anchor": "x", "type": "string"},
                           "b": {"$anchor": "x", "type": "number"}}},
                {"format": "a b;c", "type": "string"},
                {"contentEncoding": "x y;z"},
                {"contentMediaType": "not a media type"},
                {"type;evil": "string"},
                {"foo bar": 1}):
        assert s.json_schema_or_none(bad) is None, bad
    # local refs, anchors, dialect id and format tokens keep
    assert s.json_schema_or_none({
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.com/schemas/user.json",
        "$defs": {"name": {"$anchor": "name", "type": "string"}},
        "type": "object",
        "properties": {"name": {"$ref": "#/$defs/name"},
                       "when": {"type": "string", "format": "date-time"},
                       "blob": {"type": "string",
                                "contentEncoding": "base64",
                                "contentMediaType": "application/json"}},
        "x-custom": {"note": "vendor keeps"}}) is not None
    assert s.json_schema_or_none({"$ref": "#name"}) is not None
    assert s.json_schema_or_none({"$ref": "#"}) is not None


def test_shadow_duplicate_identities_and_filler_names():
    for bad in ({"properties": {"a": {"type": "string"},
                                "&#97;": {"type": "number"}}},
                {"properties": {"a": {"type": "string"},
                                "%61": {"type": "number"}}},
                {"properties": {"a": {"type": "string"},
                                "=61": {"type": "number"}}},
                {"properties": {"a\u3164": {"type": "string"}}},
                {"required": ["a", "&#97;"]},
                {"required": ["a\u3164"]},
                {"$defs": {"a": {"type": "string"},
                           "&#97;": {"type": "number"}}},
                {"dependentRequired": {"a": ["b"], "&#97;": ["c"]}},
                {"dependentRequired": {"a": ["b", "&#98;"]}}):
        assert s.json_schema_or_none(bad) is None, bad
    # case-distinct, spaced and accented property names keep
    assert s.json_schema_or_none({"properties": {
        "Name": {"type": "string"}, "name": {"type": "number"},
        "café": {"type": "string"}, "a b": {"type": "string"},
        "a-b": {"type": "string"}},
        "required": ["Name", "name", "café"]}) is not None


def test_contradictory_bounds_and_unsatisfiable_enum():
    for bad in ({"exclusiveMinimum": 10, "maximum": 5},
                {"exclusiveMinimum": 5, "maximum": 5},
                {"minimum": 10, "exclusiveMaximum": 5},
                {"minimum": 5, "exclusiveMaximum": 5},
                {"exclusiveMinimum": 5, "exclusiveMaximum": 5},
                {"multipleOf": 5e-324},
                {"type": "string", "enum": [1, 2]},
                {"type": "integer", "const": "x"},
                {"type": ["string", "null"], "enum": [1]}):
        assert s.json_schema_or_none(bad) is None, bad
    assert s.json_schema_or_none(
        {"exclusiveMinimum": 5, "maximum": 10,
         "type": "integer", "enum": [6, 7]}) is not None
    assert s.json_schema_or_none(
        {"type": ["string", "null"], "enum": ["a", None]}) is not None
    assert s.schema_fields_or_none(
        {"fields": {"a": {"type": "string", "enum": [1]}}}) is None
    assert s.schema_fields_or_none(
        {"fields": {"a": {"type": "string", "enum": ["x"]}}}) is not None


def test_discriminator_external_docs_xml_judged():
    for bad in ({"discriminator": {"propertyName": 123}},
                {"discriminator": {}},
                {"discriminator": {"propertyName": "kind",
                                   "mapping": {"a": 123}}},
                {"externalDocs": {"url": "javascript:alert(1)"}},
                {"externalDocs": {"description": "x"}},
                {"xml": {"name": 123}},
                {"xml": {"wrapped": "false"}},
                {"xml": {"attribute": "true"}}):
        assert s.json_schema_or_none(bad) is None, bad
    assert s.json_schema_or_none({
        "discriminator": {"propertyName": "kind",
                          "mapping": {"cat": "Cat"}},
        "externalDocs": {"url": "https://example.com/docs",
                         "description": "docs"},
        "xml": {"name": "user", "wrapped": True}}) is not None


def test_catastrophic_pattern_never_rides():
    for pat in ("(a+)+$", "([a-zA-Z]+)*$", "(a*)*$", "((a)+)+$",
                r"(\d+\s?)*$"):
        assert s.json_schema_or_none({"pattern": pat}) is None, pat
        assert s.pattern_or_none(pat) is None, pat
        assert s.json_schema_or_none(
            {"patternProperties": {pat: {"type": "string"}}}) is None, pat
    for pat in (r"^\d+\.\d+\.\d+$", "^[A-Z][A-Z_]*$",
                "^(ab|cd)+$", r"^[\w.-]+@[\w.-]+\.\w+$",
                "^[a-z_]+\\.[a-z_]+$"):
        assert s.json_schema_or_none({"pattern": pat}) is not None, pat
        assert s.pattern_or_none(pat) is not None, pat
