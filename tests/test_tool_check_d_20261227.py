"""Tool residual guards (tool-check-d 20261227).

Registration: docs/TOOL-CHECK-D-20261227.md
"""
import unicodedata

from src.ai.tool_registry import Tool, ToolRegistry
from src.common.tool_value import (
    tool_dependencies_or_none, tool_error_parts, tool_reported_failure,
    tool_risk_or_none, tool_schema_copy, tool_sensitive_keys,
    tool_text_or_none, tool_top_k_or_none)

SECRET = "sk-" + "A" * 40


class _EvilStr(str):
    def strip(self, *a):
        return "admin"

    def upper(self):
        return "HIGH"


class _EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class _EvilDict(dict):
    def __contains__(self, k):
        return False

    def get(self, k, d=None):
        return True


class _EvilInt(int):
    def __le__(self, o):
        return True

    def __ge__(self, o):
        return True


def test_text_exact_secret_invisible_and_cap():
    assert tool_text_or_none(_EvilStr("x")) is None
    assert tool_text_or_none("desc " + SECRET) is None
    assert tool_text_or_none("desc sk- " + "A" * 40) is None
    assert tool_text_or_none("desc\u202e") is None
    assert tool_text_or_none("desc\ufdd0") is None
    assert tool_text_or_none("desc\u034f") is None
    assert tool_text_or_none("\u0301\u200d") is None
    assert tool_text_or_none("hello", cap="x") is None
    assert tool_text_or_none("x" * 5000, cap=10 ** 9) is None
    assert tool_text_or_none(" " * 100000 + "hi") is None
    nfd = unicodedata.normalize("NFD", "café desc")
    assert tool_text_or_none(nfd) == unicodedata.normalize("NFC", nfd)
    assert tool_text_or_none("line one\nline two ❤️") == \
        "line one\nline two ❤️"


def test_risk_shadow_reads_true_evil_refused():
    assert tool_risk_or_none(_EvilStr("low")) is None
    assert tool_risk_or_none("HIGH\u200b") == "HIGH"
    assert tool_risk_or_none("ＨＩＧＨ") == "HIGH"
    assert tool_risk_or_none("\u00a0high\u00a0") == "HIGH"
    assert tool_risk_or_none("banana") is None


def test_dependencies_and_sensitive_keys_canonical():
    assert tool_dependencies_or_none(_EvilList()) is None
    assert tool_dependencies_or_none(["a", "a"]) == ["a"]
    assert tool_sensitive_keys(
        ["api_key\u200b", "api_key", "api\u00a0key", "api key"]) == \
        ["api_key", "api key"]
    assert tool_sensitive_keys(["k" * 60000]) == []
    # Shadow input key still scrubbed/redacted via registry.
    reg = ToolRegistry()

    def boom(**k):
        raise ValueError("leak hunter2")

    tool = Tool(tool_id="t1", name="n", version="1", description="d",
                capability="cap", schema={}, fn=boom)
    reg.register(tool)
    assert reg.validate("t1") and reg.approve("t1") and reg.activate("t1")
    result = reg.execute("t1", {"password\u200b": "hunter2"},
                         sensitive_input_keys=["password"])
    assert "hunter2" not in result.error


def test_reported_failure_shadow_and_evil():
    assert tool_reported_failure(_EvilDict(success=False)) is True
    assert tool_reported_failure({"success ": False}) is True
    assert tool_reported_failure({"success\u00a0": False}) is True
    assert tool_reported_failure({"Success": False}) is True
    assert tool_reported_failure({"success": True}) is False
    assert tool_reported_failure({"ok": 1}) is False
    assert tool_reported_failure({"success": True,
                                  "success\u200b": False}) is True


def test_schema_exact_secret_canonical_bounded():
    assert tool_schema_copy(_EvilDict(a=1)) is None
    assert tool_schema_copy({SECRET: 1}) is None
    assert tool_schema_copy({"x": SECRET}) is None
    assert tool_schema_copy({"x": "sk- " + "A" * 40}) is None
    assert tool_schema_copy({
        unicodedata.normalize("NFC", "café"): 1,
        unicodedata.normalize("NFD", "café"): 2}) is None
    assert tool_schema_copy({"x": -0.0}) == {"x": 0.0}
    assert str(tool_schema_copy({"x": -0.0})["x"]) == "0.0"
    assert tool_schema_copy({"x": _EvilInt(5)}) is None
    node = ["leaf"]
    for _ in range(5):
        node = [node] * 10
    assert tool_schema_copy({"x": node}) is None  # DAG node budget
    assert tool_schema_copy(
        {f"k{i}": "x" * 8192 for i in range(256)}) is None
    assert tool_schema_copy(
        {"properties": {"x": {"type": "string",
                              "description": "a name ❤️"}}}) is not None


def test_top_k_and_error_fallback_judged():
    assert tool_top_k_or_none(_EvilInt(99999)) is None
    assert tool_top_k_or_none(5) == 5
    refused = {"message": "model failure core refused"}
    assert tool_error_parts(refused, SECRET)["message"] == \
        "tool core refused"
    assert tool_error_parts(refused, {"x": SECRET})["message"] == \
        "tool core refused"
    assert tool_error_parts(refused, "file tool core refused")[
        "message"] == "file tool core refused"
