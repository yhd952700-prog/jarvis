"""patrol-entry-wiring16: jsonschema json-schema daily entry.

jsonschema is the declared JSON Schema validation authority
(dual-engine IPC contract) with no daily entry; Hughes pastes
a JSON payload plus a schema in options and sees pass/fail
with bounded error paths.  Invalid payload is a result, not
an error; bad JSON/schema/options fail closed.
"""
from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

SCHEMA = {
    "type": "object",
    "required": ["name", "qty"],
    "properties": {
        "name": {"type": "string", "minLength": 1},
        "qty": {"type": "integer", "minimum": 1},
    },
    "additionalProperties": False,
}


def test_json_schema_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "json-schema"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "jsonschema"
    assert cat["api_pending"] == 0
    # Sibling anchors must survive this batch (stale-base lesson).
    ids = [t["id"] for t in cat["tools"]]
    assert ids.count("feed-parse") == 1
    assert ids.count("hosts-check") == 1


def test_json_schema_runs_and_fails_closed():
    out = run_tool("json-schema", TextToolRunRequest(
        text='{"name": "jar", "qty": 1000}',
        options={"schema": SCHEMA}))
    assert out["result"] == {"valid": True, "error_count": 0,
                             "errors": []}
    out = run_tool("json-schema", TextToolRunRequest(
        text='{"qty": 0, "extra": 1}',
        options={"schema": SCHEMA}))
    result = out["result"]
    assert result["valid"] is False
    assert result["error_count"] == len(result["errors"]) >= 2
    paths = [e["path"] for e in result["errors"]]
    assert "qty" in paths
    bad = [
        ("not json", {"schema": SCHEMA}),
        ('{"name": "x"}', {}),
        ('{"name": "x"}', {"schema": {"type": "nope"}}),
        ('{"name": "x"}', {"schema": SCHEMA, "bogus": 1}),
        ('{"name": "x"}',
         {"schema": {"$ref": "https://example.com/s.json"}}),
        ("", {"schema": SCHEMA}),
    ]
    for text, options in bad:
        try:
            run_tool("json-schema", TextToolRunRequest(
                text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
