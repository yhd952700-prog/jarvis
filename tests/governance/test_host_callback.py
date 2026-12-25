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


# --- Slice B (2026-12-24) full-chain negative audit additions ---
# Each case below was probed fail-open before the fix: the handler
# ran (or the refusal propagated) instead of refusing fail-closed.

def test_nested_cross_space_claims_refused_handler_never_runs():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    for payload in (
        {"category": "read", "run": {"space_id": "space-2"}},
        {"category": "read", "args": {"target_space_id": "space-2"}},
        {"category": "read", "args": [{"delegate_space_id": "space-2"}]},
        {"category": "read", "employee_id": "bot-2"},
        {"category": "read", "bot_id": "bot-2"},
    ):
        resp = d.handle(_frame("tool.execute", payload))
        assert resp["ok"] is False, payload
        assert _reason(resp) in ("cross_space", "employee_mismatch")
    assert ran == []


def test_tool_category_malformed_or_case_variant_cannot_bypass_approval():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    # Case variant of a sensitive category is still sensitive.
    assert _reason(d.handle(_frame(
        "tool.execute", {"category": "External_Send"}))) == "approval_required"
    # Missing / non-string / empty category: sensitivity unknown,
    # refuse instead of executing unclassified.
    for payload in ({"tool": "send_mail"}, {"category": ["external_send"]},
                    {"category": ""}, {"category": None}):
        assert _reason(d.handle(_frame("tool.execute", payload))) \
            == "category_invalid", payload
    assert ran == []


def test_all_sensitive_categories_require_approval():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    for category in ("external_send", "publish", "spending",
                     "contract", "payment", "credential_use"):
        assert _reason(d.handle(_frame(
            "tool.execute", {"category": category}))) == "approval_required"
        # approval_id present but approver missing / non-string id
        assert _reason(d.handle(_frame(
            "tool.execute", {"category": category,
                             "approval_id": "a1"}))) \
            == "self_approve_forbidden"
        assert _reason(d.handle(_frame(
            "tool.execute", {"category": category,
                             "approval_id": {"id": "a1"},
                             "approver_id": "owner"}))) \
            == "approval_required"
    assert ran == []


def test_gate_verdicts_must_be_literal_true():
    ran = []
    tool = {"tool.execute": lambda req: ran.append(req) or {}}
    payload = {"category": "payment", "approval_id": "a1",
               "approver_id": "owner"}
    # A truthy non-True verdict ("false", 1, {"approved": ...})
    # is not an approval / allowance: fail closed.
    for verdict in ("false", 1, {"approved": True}, ["yes"]):
        d = _dispatcher(tool, approval_verifier=lambda req, v=verdict: v)
        assert _reason(d.handle(_frame("tool.execute", payload))) \
            == "approval_not_approved", verdict
    for verdict in ("false", 1, {"allowed": "yes"}, {"allowed": 1}):
        d = _dispatcher(tool, budget_checker=lambda req, v=verdict: v)
        assert _reason(d.handle(_frame(
            "tool.execute", {"category": "read"}))) \
            == "budget_exceeded", verdict
    assert ran == []


def test_approval_verifier_raising_and_tool_budget_gate():
    ran = []
    tool = {"tool.execute": lambda req: ran.append(req) or {}}
    payload = {"category": "payment", "approval_id": "a1",
               "approver_id": "owner"}

    def boom(req):
        raise RuntimeError("verifier down secret-value")

    resp = _dispatcher(tool, approval_verifier=boom).handle(
        _frame("tool.execute", payload))
    assert _reason(resp) == "approval_unverifiable"
    assert "secret-value" not in str(resp)
    # Budget gate also guards tool.execute (not only model.stream):
    # over limit / missing / raising all refuse before execution.
    for gates, reason in (
            ({"budget_checker": lambda req: False}, "budget_exceeded"),
            ({"budget_checker": None}, "budget_unverifiable"),
            ({"budget_checker": boom}, "budget_unverifiable")):
        resp = _dispatcher(tool, **gates).handle(
            _frame("tool.execute", {"category": "read"}))
        assert _reason(resp) == reason
        assert "secret-value" not in str(resp)
    assert ran == []


def test_nested_credential_ref_shape_and_result_face():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    for ref in ("vault://", "vault://../etc", "Vault://bots/bot-1",
                "vault://a b", 123, {"ref": "vault://x"}):
        assert _reason(d.handle(_frame(
            "tool.execute",
            {"category": "read", "args": {"credential_ref": ref}}))) \
            == "credential_ref_invalid", ref
    assert ran == []
    # Result face: nested credential / bypass / bad ref refused whole.
    for result in ({"x": [{"api_key": "sk-leak"}]},
                   {"auto_approve": True},
                   {"credential_ref": "sk-plain"}):
        d = _dispatcher({"budget.check": lambda req, r=result: r})
        resp = d.handle(_frame("budget.check"))
        assert resp["ok"] is False, result
        assert "sk-leak" not in str(resp)
        assert "sk-plain" not in str(resp)


def test_frame_shape_and_unknown_kind_variants_refused():
    d = _dispatcher({"model.stream": lambda req: {}})
    assert _reason(d.handle("not-a-frame")) == "frame_invalid"
    assert _reason(d.handle(_frame(type="host.response"))) == "frame_invalid"
    assert _reason(d.handle(_frame(id=""))) == "frame_invalid"
    assert _reason(d.handle(_frame(kind=None))) == "kind_unknown"
    assert _reason(d.handle(_frame(kind="MODEL.STREAM"))) == "kind_unknown"
    assert _reason(d.handle(_frame(payload=[]))) == "payload_invalid"


def test_audit_sink_failure_still_returns_refusal():
    def bad_audit(event):
        raise RuntimeError("audit down")

    resp = _dispatcher(audit=bad_audit).handle(_frame(kind="vault.read"))
    assert _reason(resp) == "kind_unknown"
