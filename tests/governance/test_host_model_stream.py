"""Provider acceptance slice B negatives for the OpenClaw host
reverse-callback ``model.stream`` face (ruling 2026-12-23 (a)).

Covered fail-closed: Space cross-boundary, approval not approved
(incl. fabricated approval_id / missing verifier), budget over
limit (incl. missing checker; provider never called), unknown
kind, plaintext credential in payload and in handler result,
invalid credential_ref, unconfigured provider (never faked).

The true-provider stream test is env-gated and skips honestly
until Hughes connects a provider in Jarvis Model Hub (Key
decision is his); a skip here means UNVERIFIED, not passed.
Run it with JARVIS_OPENCLAW_PROVIDER_ACCEPTANCE=1 and
JARVIS_OPENCLAW_PROVIDER_EMPLOYEE=<employee_id> on a machine
where Model Hub has a connected provider. No Key is read,
printed, or passed by this test. Use the repo ``.venv``
interpreter (the Model Hub import chain needs authlib; a
bare tools venv masks that as ``provider_error``), and point
``JARVIS_DATA_DIR`` at the data directory whose Model Hub
holds the connected provider when it is not the default.
"""
from __future__ import annotations

import itertools
import os

import pytest

from src.dual_engine.host_callback import HostCallbackDispatcher
from src.dual_engine.host_model_stream import build_host_handlers

_IDS = itertools.count(1)

MESSAGES = [{"role": "user", "content": "ping"}]


class _FakeProvider:
    model = "fake-model-1"

    def __init__(self, chunks=("po", "ng")):
        self._chunks = chunks
        self.closed = False
        self.seen = None

    def chat_stream(self, messages):
        self.seen = messages
        yield from self._chunks

    def close(self):
        self.closed = True


def _dispatcher(provider=None, calls=None, **over):
    def factory(employee_id, model_pk):
        if calls is not None:
            calls.append((employee_id, model_pk))
        return provider

    extra_handlers = over.pop("handlers", None)
    gates = {"budget_checker": lambda req: True,
             "approval_verifier": lambda req: True}
    gates.update(over)
    handlers = build_host_handlers(
        provider_factory=factory,
        budget_checker=gates["budget_checker"],
        approval_verifier=gates["approval_verifier"])
    if extra_handlers:
        handlers.update(extra_handlers)
    return HostCallbackDispatcher(
        space_id="space-1", employee_id="bot-1",
        handlers=handlers, **gates)


def _frame(kind="model.stream", payload=None, **over):
    frame = {"type": "host.request", "id": f"hc-{next(_IDS)}", "kind": kind,
             "space_id": "space-1", "employee_id": "bot-1",
             "payload": payload if payload is not None
             else {"messages": MESSAGES}}
    frame.update(over)
    return frame


def _reason(resp):
    assert resp["type"] == "host.response" and resp["ok"] is False
    return resp["error"]["reason"]


def test_model_stream_streams_text_only_no_credential():
    provider = _FakeProvider()
    calls = []
    resp = _dispatcher(provider, calls).handle(_frame())
    assert resp["ok"] is True
    assert resp["result"] == {"text": "pong", "chunks": ["po", "ng"],
                              "chunk_count": 2, "tool_calls": [], "model": "fake-model-1"}
    assert calls == [("bot-1", None)]
    assert provider.seen == MESSAGES and provider.closed is True
    assert "key" not in str(resp).lower()


def test_unconfigured_provider_refused_never_faked():
    resp = _dispatcher(provider=None).handle(_frame())
    assert _reason(resp) == "provider_unconfigured"


def test_provider_error_sanitised_no_secret_echo():
    class Boom:
        model = "m"

        def chat_stream(self, messages):
            raise RuntimeError("upstream said secret-value-must-not-leak")

    resp = _dispatcher(Boom()).handle(_frame())
    assert _reason(resp) == "provider_error"
    assert "secret-value" not in str(resp)


def test_empty_stream_and_invalid_messages_refused():
    assert _reason(_dispatcher(_FakeProvider(chunks=())).handle(
        _frame())) == "provider_empty_response"
    d = _dispatcher(_FakeProvider())
    assert _reason(d.handle(_frame(payload={"messages": []}))) \
        == "payload_invalid"
    assert _reason(d.handle(_frame(payload={
        "messages": [{"role": "root", "content": "x"}]}))) \
        == "payload_invalid"
    assert _reason(d.handle(_frame(payload={
        "messages": [{"role": "user", "content": 3}]}))) \
        == "payload_invalid"


def test_budget_over_limit_and_missing_checker_provider_never_called():
    calls = []
    d = _dispatcher(_FakeProvider(), calls,
                    budget_checker=lambda req: {"allowed": False})
    assert _reason(d.handle(_frame())) == "budget_exceeded"
    assert calls == []

    d = _dispatcher(_FakeProvider(), calls, budget_checker=None)
    assert _reason(d.handle(_frame())) == "budget_unverifiable"
    assert calls == []

    def boom(req):
        raise RuntimeError("ledger down secret-value")

    d = _dispatcher(_FakeProvider(), calls, budget_checker=boom)
    resp = d.handle(_frame())
    assert _reason(resp) == "budget_unverifiable"
    assert "secret-value" not in str(resp) and calls == []


def test_approval_not_approved_and_fabricated_id_refused():
    ran = []
    tool = {"tool.execute": lambda req: ran.append(req) or {"done": True}}
    payload = {"category": "external_send", "approval_id": "forged",
               "approver_id": "owner"}

    d = _dispatcher(handlers=tool,
                    approval_verifier=lambda req: False)
    assert _reason(d.handle(_frame("tool.execute", payload))) \
        == "approval_not_approved"
    assert ran == []

    d = _dispatcher(handlers=tool, approval_verifier=None)
    assert _reason(d.handle(_frame("tool.execute", payload))) \
        == "approval_unverifiable"
    assert ran == []

    d = _dispatcher(handlers=tool)
    assert _reason(d.handle(_frame(
        "tool.execute", {"category": "external_send"}))) \
        == "approval_required"
    assert ran == []


def test_unknown_kind_cross_space_plaintext_credential_refused():
    calls = []
    d = _dispatcher(_FakeProvider(), calls)
    assert _reason(d.handle(_frame(kind="vault.read"))) == "kind_unknown"
    assert _reason(d.handle(_frame(space_id="space-2"))) == "cross_space"
    assert _reason(d.handle(_frame(payload={
        "messages": MESSAGES, "space_id": "space-2"}))) == "cross_space"
    resp = d.handle(_frame(payload={
        "messages": MESSAGES, "api_key": "sk-must-not-leak"}))
    assert _reason(resp) == "plaintext_credential"
    assert "sk-must-not-leak" not in str(resp)
    assert _reason(d.handle(_frame(payload={
        "messages": MESSAGES, "credential_ref": "sk-plain"}))) \
        == "credential_ref_invalid"
    assert calls == []


def test_vault_ref_accepted_but_never_selects_or_echoes():
    # A vault:// reference is shape-valid, but Model Hub binding is
    # the only credential authority: the ref is not forwarded to
    # the provider factory and never echoed in the result.
    calls = []
    resp = _dispatcher(_FakeProvider(), calls).handle(_frame(payload={
        "messages": MESSAGES,
        "credential_ref": "vault://bots/bot-1/model"}))
    assert resp["ok"] is True
    assert calls == [("bot-1", None)]
    assert "vault://" not in str(resp)


def test_handler_result_with_credential_field_refused_whole():
    d = _dispatcher(handlers={
        "model.stream": lambda req: {"text": "x",
                                     "api_key": "sk-must-not-leak"}})
    resp = d.handle(_frame())
    assert _reason(resp) == "plaintext_credential"
    assert "sk-must-not-leak" not in str(resp)


def test_budget_and_approval_check_handlers_report_host_verdict():
    d = _dispatcher(budget_checker=lambda req: False,
                    approval_verifier=lambda req: False)
    resp = d.handle(_frame("budget.check", {}))
    assert resp["ok"] is True and resp["result"] == {"allowed": False}
    resp = d.handle(_frame("approval.check", {"approval_id": "a1"}))
    assert resp["ok"] is True and resp["result"] == {"approved": False}

    d = _dispatcher(budget_checker=None, approval_verifier=None)
    assert _reason(d.handle(_frame("budget.check", {}))) \
        == "budget_unverifiable"
    assert _reason(d.handle(_frame("approval.check", {}))) \
        == "approval_unverifiable"


@pytest.mark.skipif(
    os.environ.get("JARVIS_OPENCLAW_PROVIDER_ACCEPTANCE") != "1",
    reason="true provider stream UNVERIFIED: no Hughes-connected "
           "Model Hub provider on this machine; set "
           "JARVIS_OPENCLAW_PROVIDER_ACCEPTANCE=1 after connecting "
           "one (Key decision is Hughes's)")
def test_real_provider_stream_acceptance():
    employee = os.environ.get("JARVIS_OPENCLAW_PROVIDER_EMPLOYEE", "")
    assert employee, "set JARVIS_OPENCLAW_PROVIDER_EMPLOYEE"
    handlers = build_host_handlers(
        budget_checker=lambda req: True,
        approval_verifier=lambda req: True)
    d = HostCallbackDispatcher(
        space_id="acceptance", employee_id=employee, handlers=handlers,
        budget_checker=lambda req: True,
        approval_verifier=lambda req: True)
    resp = d.handle({
        "type": "host.request", "id": "accept-1", "kind": "model.stream",
        "space_id": "acceptance", "employee_id": employee,
        "payload": {"messages": [
            {"role": "user", "content": "Reply with the single word: pong"}]}})
    assert resp["ok"] is True, resp
    assert resp["result"]["text"].strip()
    assert resp["result"]["chunk_count"] >= 1


def test_tool_execute_assembled_but_switch_off_refuses(monkeypatch):
    # Slice B: tool.execute is assembled behind its default-off
    # switch; even with both gates green it refuses
    # tool_execute_disabled, never executes by default.
    monkeypatch.delenv("JARVIS_OPENCLAW_TOOL_EXECUTE", raising=False)
    assert "tool.execute" in build_host_handlers()
    d = _dispatcher(_FakeProvider())
    assert _reason(d.handle(_frame(
        "tool.execute", {"category": "read", "tool": "echo",
                         "args": {}}))) == "tool_execute_disabled"


def test_check_handlers_raising_gate_and_strict_verdict():
    def boom(req):
        raise RuntimeError("gate down secret-value")

    d = _dispatcher(budget_checker=boom, approval_verifier=boom)
    for kind in ("budget.check", "approval.check"):
        resp = d.handle(_frame(kind, {}))
        assert resp["ok"] is False
        assert "secret-value" not in str(resp)
    # Truthy non-True verdicts report False, never a fabricated yes.
    d = _dispatcher(budget_checker=lambda req: "false",
                    approval_verifier=lambda req: "false")
    assert d.handle(_frame("budget.check", {}))["result"] == {"allowed": False}
    assert d.handle(_frame("approval.check", {}))["result"] == {"approved": False}



def test_empty_or_notice_token_flood_capped_not_unbounded():
    # Slice C: empty strings / notice dicts never grow the char
    # total, so a flooding provider looped forever. Iteration
    # count is capped fail-closed.
    class Flood:
        model = "m"

        def chat_stream(self, messages):
            n = 0
            while n < 2_000_000:
                n += 1
                yield "" if n % 2 else {"notice": n}
            yield "done"

    resp = _dispatcher(Flood()).handle(_frame())
    assert _reason(resp) == "provider_stream_too_large"
