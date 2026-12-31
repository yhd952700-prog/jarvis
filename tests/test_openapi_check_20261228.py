"""openapi-check 20261228 guards: residual operation/parameter shapes."""
import pytest

from src.common.backend_suggest_a import generate_ts_client
from src.common.schema_value import openapi_paths_or_none, openapi_version_or_none


def _spec(paths, version="3.1.0", **kw):
    spec = {"openapi": version, "paths": paths}
    spec.update(kw)
    return spec


def _one(op=None, item=None, path="/a"):
    return _spec({path: item if item is not None else {"get": op or {}}})


def test_operation_id_garbage_and_shadow_keys_refused():
    for op in ({"operationId": "get user"},
               {"operationId": ".getUser"},
               {"operationId": "(getUser)"},
               {"operationId": "getUser;rm"},
               {"operationId": "get/user"},
               {"operationId": "caféUser"},
               {"operationId": "ｇetUser"},
               {"operationId": "getUser", "operationid": "evil"},
               {"operation_id": "getUser"},
               {"summary": "s,k-1234567890abcdefghij"},
               {"parameters": "garbage"},
               {"deprecated": "false"},
               {"tags": "admin"},
               {"unknownKey": {}}):
        assert openapi_paths_or_none(_one(op=op)) is None, op
    # Real contract shapes keep: double-underscore ids, digit ids,
    # multiline Chinese description prose mentioning Key/令牌.
    assert openapi_paths_or_none(_one(op={
        "operationId": "get_agents__agent_id__get",
        "summary": "Resolve",
        "description": "一处填 Key：验活通过才落盘。\n令牌：只回人话原因。",
        "tags": ["model-hub"], "deprecated": False,
        "responses": {"200": {"description": "ok"}}})) is not None
    assert openapi_paths_or_none(
        _one(op={"operationId": "123abc"})) is not None


def test_path_shadow_and_double_encoded_refused():
    for path in ("/a b", "/a　b", "/／admin",
                 "/%252e%252e/admin", "/%252fadmin",
                 "/users/%7Bid%7D", "/users/%7bid%7d"):
        assert openapi_paths_or_none(_one(path=path)) is None, path
    assert openapi_paths_or_none(
        _one(path="/users/{user_id}/b.json")) is not None
    assert openapi_paths_or_none(
        _one(path="/café/{id}")) is not None


def test_parameter_entries_judged():
    def item(params):
        return {"parameters": params, "get": {}}
    for params in (
            [{"name": "sk-1234567890abcdefghij", "in": "query"}],
            [{"name": "id", "in": "query"},
             {"name": "id", "in": "query"}],
            [{"name": "id", "in": "query"},
             {"name": "ｉｄ", "in": "query"}],
            [{"name": "id", "in": "body"}],
            [{"name": "id", "in": "query", "required": "false"}],
            [{"name": "id", "in": "path", "required": False}],
            [{"name": "id", "in": "query", "schema": {"type": "bogus"}}],
            [{"$ref": "#/components/parameters/x"}],
            [{"name": "id", "in": "query", "unknownKey": 1}]):
        assert openapi_paths_or_none(_one(item=item(params))) is None, params
    # Operation-level parameters are judged the same way.
    assert openapi_paths_or_none(_one(op={
        "parameters": [{"name": "id", "in": "body"}]})) is None
    assert openapi_paths_or_none(_one(item=item([
        {"name": "agent_id", "in": "path", "required": True,
         "schema": {"type": "string", "title": "Agent Id"}},
        {"name": "X-Space-Id", "in": "header", "required": False,
         "schema": {"anyOf": [{"type": "string"}, {"type": "null"}]}},
    ]))) is not None


def test_servers_empty_paths_shadow_top_and_version():
    for item in ({"servers": [{"url": "javascript:alert(1)"}], "get": {}},
                 {"servers": [{"url": "https://x.example/?k="
                                       "sk-1234567890abcdefghij"}],
                  "get": {}},
                 {"servers": [{"url": "https://user:pass@x.example"}],
                  "get": {}},
                 {"servers": [{"url": "//evil.example"}], "get": {}},
                 {"servers": [{"description": "no url"}], "get": {}}):
        assert openapi_paths_or_none(_one(item=item)) is None, item
    assert openapi_paths_or_none(_one(item={
        "servers": [{"url": "http://localhost:8080",
                     "description": "Local gateway."}],
        "get": {}})) is not None
    # Fake-empty contract and shadow top-level spelling refused.
    assert openapi_paths_or_none(_spec({})) is None
    assert openapi_paths_or_none(
        _spec({"/a": {"get": {}}}, Paths={"/evil": {"get": {}}})) is None
    with pytest.raises(ValueError):
        generate_ts_client(_spec({}))
    for version in ("3.01", "3.1.01", "3.00"):
        assert openapi_version_or_none(version) is None, version
    for version in ("3.0", "3.0.0", "3.1.0", "3.10.2"):
        assert openapi_version_or_none(version) == version
