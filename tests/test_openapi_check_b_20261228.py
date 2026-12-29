"""openapi-check-b 20261228 guards: present-field garbage shapes."""
from src.common.schema_value import openapi_paths_or_none

SECRET = "sk-1234567890abcdefghij"
OK = {"200": {"description": "ok"}}


def _spec(op=None, item=None, **top):
    spec = {"openapi": "3.1.0",
            "paths": {"/a": item if item is not None
                      else {"get": op if op is not None else {}}}}
    spec.update(top)
    return spec


def _op(**kw):
    op = {"operationId": "getA", "responses": dict(OK)}
    op.update(kw)
    return op


def test_responses_requestbody_security_externaldocs_callbacks_judged():
    for op in (
            _op(responses={}),
            _op(responses={"9999": {"description": "x"}}),
            _op(responses={SECRET: {"description": "x"}}),
            _op(responses={"200": {}}),
            _op(responses={"200": {"description": SECRET}}),
            _op(responses={"200": {"description": "ok",
                                   "content": {"evil": {}}}}),
            _op(responses={"200": {"description": "ok", "content": {
                "application/json": {"example": SECRET}}}}),
            _op(requestBody={"required": "false",
                             "content": {"application/json": {}}}),
            _op(requestBody={"content": {}}),
            _op(requestBody={"content": {"application/json": {
                "example": {"k": SECRET}}}}),
            _op(security=[{SECRET: []}]),
            _op(security=[{"apiKey": "notalist"}]),
            _op(security=["apiKey"]),
            _op(externalDocs={"url": "javascript:alert(1)"}),
            _op(callbacks={"cb": {"{$request.body#/url}": {
                "post": {"responses": {"9999": {"description": "x"}}}}}}),
            _op(tags=["Users", "users"]),
    ):
        assert openapi_paths_or_none(_spec(op=op)) is None, op
    # Real shapes keep, incl. $ref media schema and empty security
    # requirement (optional auth).
    assert openapi_paths_or_none(_spec(op=_op(
        responses={"200": {"description": "ok", "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/X"}}}},
                   "422": {"description": "bad"},
                   "default": {"description": "other"}},
        requestBody={"required": True, "content": {
            "application/json": {"schema": {"type": "object"}}}},
        security=[{"apiKey": []}, {}],
        externalDocs={"url": "https://example.com/docs"},
        tags=["users"]))) is not None


def test_extensions_and_parameter_present_fields_judged():
    for op in (
            _op(**{"x-note": SECRET}),
            _op(**{"x-‮evil": 1}),
            _op(parameters=[{"name": "q", "in": "query",
                             "style": "evil",
                             "schema": {"type": "string"}}]),
            _op(parameters=[{"name": "q", "in": "query",
                             "example": SECRET,
                             "schema": {"type": "string"}}]),
            _op(parameters=[{"name": "q", "in": "query",
                             "content": {"evil": {}}}]),
            _op(parameters=[{"name": "q", "in": "query",
                             "schema": {"type": "string"},
                             "content": {"application/json": {}}}]),
    ):
        assert openapi_paths_or_none(_spec(op=op)) is None, op
    assert openapi_paths_or_none(_spec(op=_op(
        parameters=[{"name": "q", "in": "query", "style": "form",
                     "explode": True, "example": "abc",
                     "schema": {"type": "string"}}],
        **{"x-owner": "team-a"}))) is not None


def test_server_variables_encoded_host_and_top_level_judged():
    for item in (
            {"servers": [{"url": "https://{host}/", "variables": {
                "host": {"default": SECRET}}}], "get": {}},
            {"servers": [{"url": "https://{host}/"}], "get": {}},
            {"servers": [{"url": "https://%65vil.example/"}], "get": {}},
            {"servers": [{"url": "https://example.com:99999/"}],
             "get": {}},
    ):
        assert openapi_paths_or_none(_spec(item=item)) is None, item
    for top in (
            {"servers": [{"url": "javascript:alert(1)"}]},
            {"info": {"title": SECRET, "version": "1"}},
            {"info": {"title": "T"}},
            {"tags": [{"name": "a"}, {"name": "A"}]},
            {"security": [{SECRET: []}]},
            {"externalDocs": {"url": "javascript:alert(1)"}},
            {"components": {"schemas": {SECRET: {"type": "object"}}}},
            {"components": {"bogus": {}}},
            {"unknownTop": {}},
            {"Info": {"title": "T", "version": "1"}},
    ):
        assert openapi_paths_or_none(_spec(**top)) is None, top
    # Real top-level shapes keep.
    assert openapi_paths_or_none(_spec(
        info={"title": "Jarvis Gateway API", "version": "2.0.2",
              "description": "Snapshot.\nAuth is fail-closed."},
        servers=[{"url": "http://localhost:8080",
                  "description": "Local gateway."}],
        tags=[{"name": "health", "description": "Health checks"}],
        components={"schemas": {"X": {"type": "object",
                                      "title": "Set Password"}}},
    )) is not None
    assert openapi_paths_or_none(_spec(item={
        "servers": [{"url": "https://{host}/v1", "variables": {
            "host": {"default": "example.com",
                     "enum": ["example.com"]}}}],
        "get": {}})) is not None
