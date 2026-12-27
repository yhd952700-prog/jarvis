"""toolcall-check guards: model-text parse + host tool.execute ingress."""
from types import SimpleNamespace

import pytest

from src.ai.tools.kernel_tools import parse_tool_call
from src.dual_engine.host_tool_execute import make_tool_execute_handler
from src.dual_engine.runtime import RuntimeContractError

SECRET = "sk-toolcall-secret-123"


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError(SECRET)

    def startswith(self, *a):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def items(self):
        raise RuntimeError(SECRET)


def test_parse_garbage_never_crashes_or_executes():
    assert parse_tool_call(None) is None
    assert parse_tool_call({"tool": "x"}) is None
    assert parse_tool_call(EvilStr('{"tool":"x","args":{}}')) is None
    assert parse_tool_call("") is None
    assert parse_tool_call("你好，我是贾维斯。") is None


def test_parse_duplicate_and_nonfinite_rejected():
    assert parse_tool_call(
        '{"tool":"safe","tool":"danger","args":{}}') is None
    assert parse_tool_call(
        '{"tool":"x","args":{"a":1,"a":2}}') is None
    assert parse_tool_call('{"tool":"x","args":{"a":NaN}}') is None
    assert parse_tool_call(
        '{"tool":"x","args":{"a":Infinity}}') is None


def test_parse_args_shape_strict():
    for bad in ('[1,2]', 'false', '"run"', '1', 'null'):
        assert parse_tool_call(
            '{"tool":"x","args":%s}' % bad) is None, bad
    assert parse_tool_call('{"tool":"x"}') == ("x", {})
    assert parse_tool_call(
        '{"tool":"search_memory","args":{"query":"hi"}}') == (
        "search_memory", {"query": "hi"})


def test_parse_tool_name_and_bounds():
    assert parse_tool_call('{"tool":"","args":{}}') is None
    assert parse_tool_call('{"tool":"x\\nforged","args":{}}') is None
    assert parse_tool_call(
        '{"tool":"' + "x" * 100000 + '","args":{}}') is None
    assert parse_tool_call('{"tool":"  x  ","args":{}}') == ("x", {})
    assert parse_tool_call(
        '{"tool":"x","args":{"a":"' + "y" * 500000 + '"}}') is None
    deep = '{"tool":"x","args":{"a":' + "[" * 500 + "]" * 500 + "}}"
    assert parse_tool_call(deep) is None
    assert parse_tool_call("prose " * 100000 + '"tool": "x"') is None


def test_parse_fuzzy_only_whole_call_shape():
    # Prose merely mentioning a tool JSON must not execute it.
    assert parse_tool_call(
        'I will not call {"tool": "danger", "args": {"a":1}} today'
    ) is None
    # Whole-output near-JSON still parses (small-model tolerance).
    assert parse_tool_call(
        '{"tool": "search_memory", "args": {"query": "hi"},}'
    ) == ("search_memory", {"query": "hi"})
    assert parse_tool_call(
        '```json\n{"tool":"system_status","args":{}}\n```'
    ) == ("system_status", {})


class FakeRegistry:
    def __init__(self, result=None):
        self.calls = []
        self.result = result or SimpleNamespace(
            success=True, output="done", error=None,
            timed_out=False, error_code=None)

    def execute(self, tool_id, inputs, **kw):
        self.calls.append((tool_id, inputs, kw))
        return self.result


def req(**payload):
    base = {"tool": "echo", "args": {}, "tool_call_id": "tc1"}
    base.update(payload)
    return {"employee_id": "emp1", "payload": base}


def test_host_enabled_only_true_bool():
    for bad in ("false", 1, "yes", [], {}):
        reg = FakeRegistry()
        h = make_tool_execute_handler(lambda e: reg, enabled=bad)
        with pytest.raises(RuntimeContractError):
            h(req())
        assert reg.calls == []


def test_host_request_shape_fail_closed():
    reg = FakeRegistry()
    h = make_tool_execute_handler(lambda e: reg, enabled=True)
    for bad in (None, [], {"payload": [1]}, {"payload": None},
                {"employee_id": {"api_key": SECRET},
                 "payload": {"tool": "echo", "args": {}}},
                req(tool=EvilStr("echo")),
                req(tool="echo\nforged"),
                req(args=EvilDict(a=1)),
                req(args={"a": float("nan")}),
                req(args={"a": "y" * 500000}),
                req(tool_call_id="c" * 100000),
                req(tool_call_id="c\nforged")):
        with pytest.raises(RuntimeContractError):
            h(bad)
    assert reg.calls == []
    out = h(req(args={"x": 1}))
    assert out["text"] == "done"
    assert reg.calls[0][2]["principal_id"] == "emp1"
    assert reg.calls[0][2]["correlation_id"] == "tc1"


def test_host_result_scrubbed_and_bounded():
    reg = FakeRegistry(SimpleNamespace(
        success=True,
        output={"api_key": SECRET, "nested": {"token": SECRET},
                "ok": 1},
        error=None, timed_out=False, error_code=None))
    h = make_tool_execute_handler(lambda e: reg, enabled=True)
    out = h(req())
    assert SECRET not in out["text"]
    assert '"ok": 1' in out["text"]

    reg = FakeRegistry(SimpleNamespace(
        success="false", output=None, error={"api_key": SECRET},
        timed_out="false", error_code="e" * 100000))
    h = make_tool_execute_handler(lambda e: reg, enabled=True)
    out = h(req())
    assert out["details"]["success"] is False
    assert out["details"]["timed_out"] is False
    assert out["details"]["error_code"] is None
    assert SECRET not in out["text"]
