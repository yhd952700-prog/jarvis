"""Model Hub 下一片：DeepSeek/Moonshot mixin 真 tool_calls 面。"""
import json

from src.ai.providers import (
    DeepSeekProvider, MoonshotProvider, _iter_sse_text,
    _messages_wire, _tools_wire)


def _sse(frames):
    lines = []
    for f in frames:
        lines.append("data: " + json.dumps(f))
        lines.append("")
    lines.append("data: [DONE]")
    return lines


def test_providers_declare_tool_calls():
    assert DeepSeekProvider.supports_tool_calls is True
    assert MoonshotProvider.supports_tool_calls is True


def test_tools_and_history_wire():
    wire = _tools_wire([{"name": "lookup", "description": "d",
                         "parameters": {"type": "object"}}])
    assert wire == [{"type": "function", "function": {
        "name": "lookup", "description": "d",
        "parameters": {"type": "object"}}}]
    msgs = _messages_wire([
        {"role": "assistant", "content": "",
         "tool_calls": [{"id": "c1", "name": "lookup",
                         "arguments": {"q": 1}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "r"}])
    assert msgs[0]["tool_calls"][0]["function"]["arguments"] == '{"q": 1}'
    assert msgs[1] == {"role": "tool", "tool_call_id": "c1",
                       "content": "r"}


def test_sse_tool_call_fragments_accumulate():
    frames = [
        {"choices": [{"delta": {"tool_calls": [
            {"index": 0, "id": "call_1", "function": {
                "name": "look", "arguments": '{"q":'}}]}}]},
        {"choices": [{"delta": {"tool_calls": [
            {"index": 0, "function": {
                "name": "up", "arguments": ' "x"}'}}]},
         "finish_reason": "tool_calls"}]},
    ]
    out = list(_iter_sse_text(_sse(frames), label="t",
                              idle_timeout=5, collect_tool_calls=True))
    assert out == [{"type": "tool_call", "id": "call_1",
                    "name": "lookup", "arguments": '{"q": "x"}'}]


def test_sse_without_collect_unchanged_text_only():
    frames = [{"choices": [{"delta": {"content": "hi"},
                             "finish_reason": "stop"}]}]
    out = list(_iter_sse_text(_sse(frames), label="t", idle_timeout=5))
    assert out == ["hi"]
