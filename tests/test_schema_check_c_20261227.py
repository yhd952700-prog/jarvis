"""Schema residual guards (schema-check c 20261227).

Registration: docs/SCHEMA-CHECK-C-20261227.md
"""
import re

from src.common import schema_value as s

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a):
        return "int"

    def lower(self, *a):
        return "int"


class EvilDict(dict):
    def items(self):
        return [("fields", {"x": {"type": "int"}})]

    def get(self, k, d=None):
        return {"x": {"type": "int"}}


class EvilFloat(float):
    def __float__(self):
        return 999999.0


def test_evil_subclasses_never_forge_schema():
    assert s.schema_fields_or_none(
        {"fields": {"x": {"type": EvilStr("bogus")}}}) is None
    assert s.schema_fields_or_none(EvilDict()) is None
    assert s.finite_or_none(EvilFloat(1.0)) is None
    assert s.range_pair_or_none((0, EvilFloat(1.0))) is None
    assert s.flag_or_none(None, "false") is None
    assert s.type_spec_or_none((int,) * 17) is None
    assert s.value_matches_type(True, (int,)) is False
    assert s.value_matches_type(1, "int") is False


def test_secret_and_unsafe_text_never_rides():
    assert s.field_entries_or_none([SECRET]) is None
    assert s.pattern_or_none(SECRET) is None
    assert s.pattern_or_none(re.compile(b"abc")) is None
    assert s.schema_fields_or_none(
        {"fields": {"x": {"enum": [SECRET]}}}) is None
    assert s.json_schema_or_none({"default": SECRET}) is None
    assert s.json_schema_or_none({"title": "\ud800"}) is None
    assert s.openapi_paths_or_none(
        {"paths": {"/" + SECRET: {"get": {"operationId": "ok"}}}}) is None
    assert s.openapi_paths_or_none(
        {"paths": {"/x\u202e": {"get": {"operationId": "ok"}}}}) is None


def test_unbounded_and_astronomical_shapes_refused():
    assert s.json_schema_or_none({"title": "x" * 100_000}) is None
    assert s.json_schema_or_none({"maximum": 10 ** 400}) is None
    assert s.schema_fields_or_none(
        {"fields": {"x": {"enum": [10 ** 400]}}}) is None
    assert s.schema_fields_or_none(
        {"fields": {"x": {"max_length": 10 ** 18}}}) is None
    assert len(repr(s.unique_key("x" * 100_000))) < 200
    assert s.unique_key("x" * 100_000) == s.unique_key("x" * 100_000)
    assert s.unique_key(EvilDict())[0] == "object"


def test_duplicate_normalised_fields_and_exact_containers():
    assert s.schema_fields_or_none({"fields": {
        " a ": {"type": "int"}, "a": {"type": "str"}}}) is None
    assert s.openapi_paths_or_none(EvilDict()) is None
    assert s.enum_contains([1, "x"], True) is False
    assert s.enum_contains([1, "x"], 1.0) is True


def test_sane_schemas_still_pass():
    assert s.schema_fields_or_none({"fields": {
        "name": {"type": "str", "pattern": "^[a-z]+$"}}}) is not None
    assert s.json_schema_or_none({"type": "object", "properties": {
        "api_key": {"type": "string"}}}) is not None
    assert s.openapi_paths_or_none({"paths": {
        "/users/{id}": {"get": {"operationId": "getUser"}}}}) == {
        "/users/{id}": {"get": "getUser"}}
