"""Route I expansion v4: schema edge cases, lifecycle, secret redaction.

All behaviours probed live before pinning (2026-12-31). Real
ToolRegistry/ToolRouter runs. LLM tool-choice NOT_VERIFIED.
"""
from __future__ import annotations

from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter, validate_tool_inputs


def _tool(tid, cap, fn):
    return Tool(tool_id=tid, name=tid, version="1", description="t",
                capability=cap, schema={"type": "object", "properties": {}},
                fn=fn, permission="workspace.read")


def test_non_finite_numbers_rejected():
    schema = {"type": "object", "properties": {"x": {"type": "number"}}}
    assert validate_tool_inputs(schema, {"x": float("nan")})
    assert validate_tool_inputs(schema, {"x": float("inf")})
    assert validate_tool_inputs(schema, {"x": 1.5}) == []


def test_required_none_counts_as_missing():
    schema = {"type": "object",
              "properties": {"x": {"type": "string"}}, "required": ["x"]}
    assert validate_tool_inputs(schema, {"x": None})
    assert validate_tool_inputs(schema, {"x": "ok"}) == []


def test_legacy_shorthand_schema_enforced():
    assert validate_tool_inputs({"path": "str"}, {"path": 123})
    assert validate_tool_inputs({"path": "str"}, {"path": "/tmp"}) == []


def test_nested_required_and_array_of_objects_enforced():
    nested = {"type": "object", "properties": {"o": {
        "type": "object", "properties": {"a": {"type": "integer"}},
        "required": ["a"]}}}
    assert validate_tool_inputs(nested, {"o": {}})
    arr = {"type": "object", "properties": {"l": {
        "type": "array", "items": {"type": "object",
        "properties": {"a": {"type": "integer"}}, "required": ["a"]}}}}
    assert validate_tool_inputs(arr, {"l": [{"a": "s"}]})
    assert validate_tool_inputs(arr, {"l": [{"a": 1}]}) == []


def test_unactivated_tool_not_executable():
    reg = ToolRegistry()
    reg.register(_tool("a", "cap.x", lambda: "A"))
    assert not ToolRouter(reg).execute("cap.x", {}).success


def test_duplicate_registration_overwrites_definition():
    reg = ToolRegistry()
    reg.register(_tool("a", "cap.x", lambda: "old"))
    reg.register(_tool("a", "cap.x", lambda: "new"))
    assert reg.validate("a") and reg.approve("a") and reg.activate("a")
    assert ToolRouter(reg).execute("cap.x", {}).output == "new"


def test_secret_in_tool_error_is_redacted():
    def boom():
        raise RuntimeError("api_key=sk-SECRET123456789")
    reg = ToolRegistry()
    reg.register(_tool("s", "cap.s", boom))
    assert reg.validate("s") and reg.approve("s") and reg.activate("s")
    result = ToolRouter(reg).execute("cap.s", {})
    assert not result.success
    assert "SECRET" + "123456789" not in str(result.output)
    assert "SECRET" + "123456789" not in str(result.error)
