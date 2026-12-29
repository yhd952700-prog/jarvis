"""openapi-check-c 20261228 guards: component bodies, path params, URLs."""
from src.common.schema_value import openapi_paths_or_none

SECRET = "sk-" + "a" * 40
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


def test_component_bodies_judged():
    for components in (
            {"examples": {"e": {"value": SECRET}}},
            {"responses": {"r": {"description": 123}}},
            {"parameters": {"p": {"name": "x;evil", "in": "body"}}},
            {"requestBodies": {"r": {"content": {"evil": {}}}}},
            {"headers": {"h": {"example": SECRET}}},
            {"links": {"l": {"operationRef": "https://evil.example/x"}}},
            {"callbacks": {"c": {"{$request.body#/cb}": {
                "post": {"operationId": "x y"}}}}},
            {"pathItems": {"p": {"get": {"operationId": "x y"}}}},
            {"schemas": {"S": {"$ref": "file:///etc/passwd"}}},
            {"securitySchemes": {"o": {"type": "oauth2", "flows": {
                "implicit": {"authorizationUrl": "javascript:x",
                             "scopes": {"a": 123}}}}}},
            {"securitySchemes": {"o": {"type": "apiKey", "name": SECRET,
                                       "in": "header"}}},
            {"securitySchemes": {"o": {"type": "http",
                                       "scheme": "bearer;evil"}}},
    ):
        assert openapi_paths_or_none(
            _spec(components=components)) is None, components
    assert openapi_paths_or_none(_spec(components={
        "schemas": {"X": {"type": "object", "title": "Set Password"}},
        "parameters": {"p": {"name": "q", "in": "query"}},
        "securitySchemes": {"o": {"type": "oauth2", "flows": {
            "authorizationCode": {
                "authorizationUrl": "https://example.com/auth",
                "tokenUrl": "https://example.com/token",
                "scopes": {"read": "read things"}}}}},
    })) is not None


def test_media_schema_header_link_encoding_bodies_judged():
    for op in (
            _op(responses={"200": {"description": "ok", "content": {
                "application/json": {"schema": {
                    "$ref": "https://evil.example/s.json"}}}}}),
            _op(responses={"200": {"description": "ok", "content": {
                "application/json": {"schema": {
                    "type": "string", "pattern": "(a+)+$"}}}}}),
            _op(responses={"200": {"description": "ok", "headers": {
                "X-A": {"example": SECRET}}}}),
            _op(responses={"200": {"description": "ok", "links": {
                "l": {"operationRef": "https://evil.example/x"}}}}),
            _op(responses={"200": {"description": "ok", "content": {
                "multipart/form-data": {"encoding": {"f": {
                    "contentType": "evil", "style": "evil",
                    "explode": "false"}}}}}}),
            _op(parameters=[{"name": "q", "in": "query", "examples": {
                "e": {"externalValue": "javascript:x"}}}]),
    ):
        assert openapi_paths_or_none(_spec(op=op)) is None, op
    assert openapi_paths_or_none(_spec(op=_op(
        responses={"200": {"description": "ok",
                           "headers": {"X-A": {"schema": {
                               "type": "string"}}},
                           "links": {"l": {"operationId": "getA"}}}}))
    ) is not None


def test_path_param_reconciliation_and_path_shapes():
    assert openapi_paths_or_none(_spec(item={
        "get": _op()})) is not None
    # Both sides present but mismatched is refused; a wholly
    # undeclared template keeps (established minimal shape).
    spec = _spec()
    spec["paths"]["/u/{id}"] = {"get": {
        "operationId": "getU", "responses": dict(OK), "parameters": [
            {"name": "other", "in": "path", "required": True}]}}
    assert openapi_paths_or_none(spec) is None
    for path in ("/a\u2044b", "/a\u3164b", "/a=20b",
                 "/alice&ampbob", "/a\u3002b"):
        spec = _spec()
        spec["paths"][path] = {"get": {
            "operationId": "getB", "responses": dict(OK)}}
        assert openapi_paths_or_none(spec) is None, path
    spec = _spec()
    spec["paths"]["/u/{id}"] = {"get": {
        "operationId": "getU", "responses": dict(OK), "parameters": [
            {"name": "id", "in": "path", "required": True,
             "schema": {"type": "string"}}]}}
    assert openapi_paths_or_none(spec) is not None


def test_info_and_url_shapes_judged():
    for top in (
            {"info": {"title": "T", "version": "1", "summary": SECRET}},
            {"info": {"title": "T", "version": "1",
                      "contact": {"name": SECRET}}},
            {"info": {"title": "T", "version": "1", "license": {
                "name": "MIT", "identifier": "x;evil"}}},
            {"servers": [{"url": "http://2130706433/admin"}]},
            {"servers": [{"url": "http://0x7f000001/admin"}]},
            {"servers": [{"url": "http://127.1/admin"}]},
            {"servers": [{"url": "https://example.com/#frag"}]},
            {"servers": [{"url": "/api/%2e%2e/admin"}]},
            {"servers": [{"url": "https://example.com:0443/"}]},
    ):
        assert openapi_paths_or_none(_spec(**top)) is None, top
    assert openapi_paths_or_none(_spec(
        info={"title": "T", "version": "1", "summary": "short",
              "contact": {"name": "Team"},
              "license": {"name": "MIT", "identifier": "MIT"}},
        servers=[{"url": "http://localhost:8080"}],
        jsonSchemaDialects="https://json-schema.org/draft/2020-12/schema",
    )) is not None


def test_data_shadow_duplicates_and_canonical_maps():
    for op in (
            _op(**{"x-note": "\u3164\u3164"}),
            _op(responses={"200": {"description": "ok", "content": {
                "application/json": {"example": {"a": 1,
                                                 "&#97;": 2}}}}}),
            _op(responses={"200": {"description": "ok"},
                           200: {"description": "ok2"}}),
            _op(responses={"200": {"description": "ok", "content": {
                "application/json": {},
                "application/json;charset=utf-8": {}}}}),
    ):
        assert openapi_paths_or_none(_spec(op=op)) is None, op
    assert openapi_paths_or_none(_spec(
        security=[{"o": ["read", "re&#97;d"]}])) is None
    # Webhook path-item summary is a real shape and keeps.
    assert openapi_paths_or_none(_spec(webhooks={"w": {
        "summary": "hi",
        "post": {"operationId": "wOp", "responses": dict(OK)}}})) \
        is not None
