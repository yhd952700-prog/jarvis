"""stream-check guards: host model.stream residual shapes fail closed."""
from __future__ import annotations

import os

import pytest

from src.dual_engine.host_model_stream import (
    make_budget_check_handler,
    make_model_stream_handler,
)
from src.dual_engine.runtime import RuntimeContractError

SECRET = "sk-secret-123"
MSG = [{"role": "user", "content": "hi"}]


class _Provider:
    model = "m1"
    supports_tool_calls = True

    def __init__(self, tokens=("hi",), **kw):
        self._tokens = tokens
        for k, v in kw.items():
            setattr(self, k, v)
        self.seen_tools = None

    def chat_stream(self, messages, tools=None):
        self.seen_tools = tools
        return self._tokens() if callable(self._tokens) else self._tokens


def _handler(provider=None, calls=None):
    def factory(employee_id, model_pk):
        if calls is not None:
            calls.append((employee_id, model_pk))
        return provider if provider is not None else _Provider()
    return make_model_stream_handler(factory)


def _req(payload=None, **over):
    req = {"employee_id": "e1",
           "payload": payload if payload is not None else {"messages": MSG}}
    req.update(over)
    return req


def test_garbage_req_payload_neutral_refusal_no_crash_no_echo():
    for req in ([], "x", _req(payload=["x"]), _req(payload="apiKey"),
                _req(payload=42)):
        with pytest.raises(RuntimeContractError) as ei:
            _handler()(req)
        assert SECRET not in str(ei.value)

    class Evil(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    for req in (_req(payload=Evil(messages=MSG)),
                _req(payload={"messages": [Evil(role="user", content="hi")]}),
                Evil(employee_id="e1", payload={"messages": MSG})):
        with pytest.raises(RuntimeContractError) as ei:
            _handler()(req)
        assert SECRET not in str(ei.value)


def test_container_employee_and_garbage_model_pk_never_reach_factory():
    calls = []
    for req in (_req(employee_id={"api_key": SECRET}),
                _req(employee_id="e" * 100000),
                _req(payload={"messages": MSG, "model_pk": "x" * 100000}),
                _req(payload={"messages": MSG, "model_pk": "a\nb"}),
                _req(payload={"messages": MSG, "model_pk": {"k": SECRET}})):
        with pytest.raises(RuntimeContractError):
            _handler(calls=calls)(req)
    assert calls == []


def test_tools_judged_secret_dropped_bounds_and_name():
    os.environ["JARVIS_OPENCLAW_MODEL_TOOLS"] = "1"
    provider = _Provider()
    out = _handler(provider)(_req(payload={
        "messages": MSG,
        "tools": [{"name": "t", "description": "d" * 100000,
                   "parameters": {"api_key": SECRET,
                                  "nested": {"token": SECRET, "q": "x"}}}]}))
    assert out["text"] == "hi"
    tool = provider.seen_tools[0]
    assert SECRET not in str(tool)
    assert len(tool["description"]) <= 4000
    assert tool["parameters"]["nested"] == {"q": "x"}
    with pytest.raises(RuntimeContractError):
        _handler()(_req(payload={
            "messages": MSG,
            "tools": [{"name": "t\nFAKE", "parameters": {}}]}))


def test_message_tool_calls_capped_and_secret_args_dropped():
    os.environ["JARVIS_OPENCLAW_MODEL_TOOLS"] = "1"
    many = [{"id": str(i), "name": "t", "arguments": {}}
            for i in range(500)]
    with pytest.raises(RuntimeContractError):
        _handler()(_req(payload={"messages": [
            {"role": "assistant", "content": "", "tool_calls": many}]}))
    with pytest.raises(RuntimeContractError):
        _handler()(_req(payload={"messages": [
            {"role": "tool", "content": "x",
             "tool_call_id": "y" * 100000}]}))


def test_provider_stream_shape_and_tool_call_judged():
    # Bare string / dict stream is not a token stream: no char-split fake.
    for tokens in ("hello", {"hi": 1}, 42, None):
        with pytest.raises(RuntimeContractError):
            _handler(_Provider(tokens))(_req())
    out = _handler(_Provider([
        {"type": "tool_call", "id": "i1", "name": "t",
         "arguments": {"token": SECRET, "q": 1}}]))(_req())
    assert out["tool_calls"][0]["arguments"] == {"q": 1}
    assert SECRET not in str(out)
    with pytest.raises(RuntimeContractError):
        _handler(_Provider([
            {"type": "tool_call", "id": "i" * 100000, "name": "t",
             "arguments": {}}]))(_req())


def test_supports_flag_only_true_and_model_echo_bounded():
    os.environ["JARVIS_OPENCLAW_MODEL_TOOLS"] = "1"
    with pytest.raises(RuntimeContractError) as ei:
        _handler(_Provider(supports_tool_calls="false"))(_req(payload={
            "messages": MSG,
            "tools": [{"name": "t", "parameters": {}}]}))
    assert ei.value.reason == "tools_unsupported"
    out = _handler(_Provider(model="m\n" + SECRET + "x" * 100000))(_req())
    assert len(out["model"]) <= 256
    assert "\n" not in out["model"]


def test_budget_evil_verdict_neutral():
    class Evil(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    handler = make_budget_check_handler(lambda req: Evil(allowed=True))
    assert handler({}) == {"allowed": False}
    assert make_budget_check_handler(
        lambda req: {"allowed": True})({}) == {"allowed": True}
