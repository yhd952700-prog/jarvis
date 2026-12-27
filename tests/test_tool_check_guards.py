"""Tool shape judgement guards (tool-check 20261226).

Registration: docs/TOOL-CHECK-20261226.md
"""
import math

import pytest

from src.ai.tool_registry import (
    Tool, ToolRegistry, ToolRouter, validate_tool_inputs)
from src.ai.tools.base import (
    BaseTool, ParameterSchema, ToolCategory,
    BaseToolRegistry as BaseRegistry, ToolResult)
from src.ai.tools.executor import ToolExecutor


def _tool(**kw):
    data = dict(tool_id="t1", name="n", version="1", description="d",
                capability="cap", schema={}, fn=lambda **k: {"ran": k})
    data.update(kw)
    return Tool(**data)


def _active(reg, tool):
    reg.register(tool)
    assert reg.validate(tool.tool_id)
    assert reg.approve(tool.tool_id)
    assert reg.activate(tool.tool_id)
    return tool


def test_permission_and_success_false_strings_never_pass():
    reg = ToolRegistry(permission_checker=lambda p, perm: "false")
    _active(reg, _tool(permission="workspace.write"))
    assert reg.execute("t1", {}).success is False
    reg = ToolRegistry()
    _active(reg, _tool(fn=lambda **k: {"success": "false", "error": "no"}))
    result = reg.execute("t1", {})
    assert result.success is False and result.error == "no"
    reg = ToolRegistry()
    _active(reg, _tool(fn=lambda **k: {"success": 0, "error": "zero"}))
    assert reg.execute("t1", {}).success is False


def test_non_mapping_inputs_and_garbage_ids_never_execute():
    calls = []
    reg = ToolRegistry()
    _active(reg, _tool(fn=lambda **k: calls.append(k) or {"ok": 1}))
    for bad in (["x"], None, "x", 42):
        assert reg.execute("t1", bad).success is False
    assert calls == []
    assert reg.execute(["t1"], {}).success is False
    assert reg.get(["t1"]) is None
    assert reg.status(["t1"]) is None
    assert reg.validate(["t1"]) is False
    assert ToolRouter(reg).route(["cap"]) is None
    assert ToolRouter(reg).execute("cap", ["x"]).success is False
    assert calls == []


def test_registered_tool_is_a_judged_copy_not_live_alias():
    reg = ToolRegistry()
    tool = _active(reg, _tool(fn=lambda **k: {"orig": 1}))
    tool.fn = lambda **k: {"hijacked": 1}
    tool.permission = None
    tool.schema["x"] = {"type": "string"}
    assert reg.get("t1") is not tool
    assert reg.execute("t1", {}).output == {"orig": 1}
    got = reg.get("t1")
    got.fn = lambda **k: {"hijacked": 2}
    assert reg.execute("t1", {}).output == {"orig": 1}
    reg.register(_tool(fn=lambda **k: {"new": 1}))
    assert reg.status("t1").value == "registered"  # refresh re-approves
    assert reg.execute("t1", {}).success is False


def test_tool_shape_and_timeout_judged():
    for kw in (dict(tool_id=["x"]), dict(tool_id=""), dict(name=["n"]),
               dict(capability=["c"]), dict(permission=["p"]),
               dict(dependencies="abc"), dict(risk=["HIGH"]),
               dict(risk="banana"), dict(schema=[]),
               dict(version=["1"]), dict(description=["d"])):
        with pytest.raises(ValueError):
            ToolRegistry().register(_tool(**kw))
    for bad in (math.nan, math.inf, -5, 0, True, "5", "x", 601):
        with pytest.raises(ValueError):
            ToolRegistry(timeout_seconds=bad)
    assert ToolRegistry(timeout_seconds=0.5).timeout_seconds == 0.5
    with pytest.raises(ValueError):
        ToolRegistry(permission_checker="yes")


def test_schema_judgement_fail_closed():
    assert validate_tool_inputs(
        {"properties": {"x": {"type": "bogus"}}}, {"x": 1})
    assert validate_tool_inputs(
        {"properties": {"x": {"enum": "abc"}}}, {"x": "b"})
    assert validate_tool_inputs(
        {"required": "name", "properties": {}}, {"n": 1})
    assert validate_tool_inputs({"required": [["x"]]}, {"x": 1})
    assert validate_tool_inputs(
        {"properties": {}, "additionalProperties": "false"}, {"x": 1})
    assert validate_tool_inputs(
        {"properties": {"x": {"type": "number"}}}, {"x": math.nan})
    assert validate_tool_inputs(
        {"properties": {"x": {"type": "integer"}}}, {"x": True})
    assert validate_tool_inputs({"properties": {"x": {"type": "string"}}},
                                {"x": "ok"}) == []


def test_audit_digest_and_sensitive_keys_never_crash_or_leak():
    reg = ToolRegistry()
    _active(reg, _tool(fn=lambda **k: {"ok": 1}))
    cyc = {}
    cyc["self"] = cyc
    assert reg.execute("t1", {"c": cyc}).success is True
    reg = ToolRegistry()

    def boom(**k):
        raise ValueError("leak hunter2")

    _active(reg, _tool(fn=boom))
    result = reg.execute("t1", {"password": "hunter2"},
                         sensitive_input_keys="password")
    assert "hunter2" not in result.error


def test_parameter_schema_and_result_shape():
    with pytest.raises(ValueError):
        ParameterSchema(name=["x"])
    with pytest.raises(ValueError):
        ParameterSchema(name="x", type="str")
    with pytest.raises(ValueError):
        ParameterSchema(name="x", required="false")
    with pytest.raises(ValueError):
        ParameterSchema(name="x", type=str, choices="abc")
    with pytest.raises(ValueError):
        ParameterSchema(name="x", type=str, pattern="[")
    ps = ParameterSchema(name="x", type=float, min_value=0)
    assert ps.validate(math.nan)[0] is False
    with pytest.raises(ValueError):
        ToolResult(status="success")
    with pytest.raises(ValueError):
        ToolResult(metadata=[])
    with pytest.raises(ValueError):
        ToolResult(execution_time_ms=math.nan)
    assert ToolResult.success({"a": 1}).to_dict()["status"] == "success"


class _Echo(BaseTool):
    name = "echo"
    description = "echo things"
    category = ToolCategory.UTILITY
    parameters = [ParameterSchema(name="text", type=str)]

    def _execute(self, **kwargs):
        return {"text": kwargs.get("text")}


def test_base_registry_and_executor_shape():
    reg = BaseRegistry()
    reg.register(_Echo())
    assert reg.get(["echo"]) is None
    assert reg.has(["echo"]) is False
    assert reg.unregister(["echo"]) is False
    with pytest.raises(ValueError):
        ToolExecutor(default_timeout=math.nan)
    ex = ToolExecutor(reg)
    assert ex.select_tools(["echo"]) == []
    assert ex.select_tools("echo", top_k=-1) == []
    assert ex.select_tools("echo", top_k=True) == []
    assert ex.execute(["echo"]).ok is False
    assert ex.execute("echo", timeout="x", text="hi").ok is False
    assert ex.execute("echo", text="hi").ok is True
