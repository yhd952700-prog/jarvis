"""Negative tests for the OpenClaw host reverse-callback IPC
(ruling 2026-12-23 option (a)). Every refusal must be fail-closed;
agent.step wiring is not claimed here."""
from src.dual_engine.host_callback import HostCallbackDispatcher


def _dispatcher(handlers=None, audit=None, **gates):
    gates.setdefault("budget_checker", lambda req: True)
    gates.setdefault("approval_verifier", lambda req: True)
    return HostCallbackDispatcher(
        space_id="space-1", employee_id="bot-1",
        handlers=handlers or {}, audit=audit, **gates)


def _frame(kind="model.stream", payload=None, **over):
    frame = {"type": "host.request", "id": "hc-1", "kind": kind,
             "space_id": "space-1", "employee_id": "bot-1",
             "payload": payload if payload is not None else {}}
    frame.update(over)
    return frame


def _reason(resp):
    assert resp["type"] == "host.response" and resp["ok"] is False
    return resp["error"]["reason"]


def test_valid_model_stream_dispatches_to_host_handler():
    seen = {}
    d = _dispatcher({"model.stream": lambda req: seen.update(req) or {"text": "hi"}})
    resp = d.handle(_frame(payload={"messages": []}))
    assert resp == {"type": "host.response", "id": "hc-1", "ok": True,
                    "result": {"text": "hi"}}
    assert seen["space_id"] == "space-1" and seen["employee_id"] == "bot-1"


def test_unknown_kind_missing_space_cross_space_refused_and_audited():
    events = []
    d = _dispatcher(audit=events.append)
    assert _reason(d.handle(_frame(kind="vault.read"))) == "kind_unknown"
    assert _reason(d.handle(_frame(space_id=""))) == "space_missing"
    assert _reason(d.handle(_frame(space_id="space-2"))) == "cross_space"
    assert _reason(d.handle(_frame(employee_id="bot-2"))) == "employee_mismatch"
    assert _reason(d.handle(_frame(payload={"space_id": "space-2"}))) == "cross_space"
    assert len(events) == 5
    assert all(e["event"] == "host_callback_refused" for e in events)


def test_plaintext_credential_and_bypass_refused():
    d = _dispatcher({"model.stream": lambda req: {}})
    assert _reason(d.handle(_frame(payload={"api_key": "sk-x"}))) == "plaintext_credential"
    assert _reason(d.handle(_frame(payload={"nested": {"token": "x"}}))) == "plaintext_credential"
    assert _reason(d.handle(_frame(payload={"auto_approve": True}))) == "approval_bypass"


def test_sensitive_tool_needs_prior_non_bot_approval():
    d = _dispatcher({"tool.execute": lambda req: {"done": True}})
    assert _reason(d.handle(_frame(
        "tool.execute", {"category": "external_send"}))) == "approval_required"
    assert _reason(d.handle(_frame(
        "tool.execute", {"category": "external_send",
                         "approval_id": "a1",
                         "approver_id": "bot-1"}))) == "self_approve_forbidden"
    resp = d.handle(_frame(
        "tool.execute", {"category": "external_send",
                         "approval_id": "a1", "approver_id": "owner"}))
    assert resp["ok"] is True


def test_unwired_handler_and_handler_error_fail_closed_sanitised():
    assert _reason(_dispatcher().handle(_frame("budget.check"))) == "handler_unwired"

    def boom(req):
        raise RuntimeError("secret-value-must-not-leak")

    resp = _dispatcher({"budget.check": boom}).handle(_frame("budget.check"))
    assert _reason(resp) == "handler_error"
    assert "secret-value" not in str(resp)
