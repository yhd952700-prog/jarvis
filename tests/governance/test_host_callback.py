"""Negative tests for the OpenClaw host reverse-callback IPC
(ruling 2026-12-23 option (a)). Every refusal must be fail-closed;
agent.step wiring is not claimed here."""
import itertools
import threading
import time

from src.dual_engine.host_callback import HostCallbackDispatcher

_IDS = itertools.count(1)


def _dispatcher(handlers=None, audit=None, **gates):
    gates.setdefault("budget_checker", lambda req: True)
    gates.setdefault("approval_verifier", lambda req: True)
    return HostCallbackDispatcher(
        space_id="space-1", employee_id="bot-1",
        handlers=handlers or {}, audit=audit, **gates)


def _frame(kind="model.stream", payload=None, **over):
    # Unique id per frame: the dispatcher refuses replayed ids
    # (slice C), so only the replay test reuses an id on purpose.
    frame = {"type": "host.request", "id": f"hc-{next(_IDS)}", "kind": kind,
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
    frame = _frame(payload={"messages": []})
    resp = d.handle(frame)
    assert resp == {"type": "host.response", "id": frame["id"], "ok": True,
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


# --- Slice C (2026-12-25) residual negatives ---
# Probed fail-open before the fix: encoding variants, nested
# employee claims, result-face cross-Space, frame replay,
# budget check-then-act race, deep/cyclic payloads crashing
# handle() instead of refusing.

def test_encoding_variants_cannot_bypass_gates():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    # Category spelling variants of sensitive categories stay
    # sensitive (padding, hyphen/space separators, fullwidth,
    # zero-width joiner inside the word).
    for category in (" payment ", "external-send", "external send",
                     "ｐａｙｍｅｎｔ", "pay\u200bment"):
        assert _reason(d.handle(_frame(
            "tool.execute", {"category": category}))) \
            == "approval_required", category
    assert _reason(d.handle(_frame(
        "tool.execute", {"category": "   "}))) == "category_invalid"
    # Key spelling variants of secret / bypass / claim fields.
    cases = [
        ({"category": "read", "api-key": "sk-x"}, "plaintext_credential"),
        ({"category": "read", " API_KEY ": "sk-x"}, "plaintext_credential"),
        ({"category": "read", "ａｐｉ＿ｋｅｙ": "sk-x"},
         "plaintext_credential"),
        ({"category": "read", "skipApproval": True}, "approval_bypass"),
        ({"category": "read", "skip-approval": True}, "approval_bypass"),
        ({"category": "read", "args": {"spaceId": "space-2"}},
         "cross_space"),
        ({"category": "read", "args": {"SPACE_ID": "space-2"}},
         "cross_space"),
        ({"category": "read", "args": {" space_id ": "space-2"}},
         "cross_space"),
        ({"category": "read", "args": {"employee_id": "bot-2"}},
         "employee_mismatch"),
        ({"category": "read", "args": [{"botId": "bot-2"}]},
         "employee_mismatch"),
        ({"category": "read", "args": {"credentialRef": "sk-plain"}},
         "credential_ref_invalid"),
        ({"category": "payment", "approval_id": "a1",
          "approver_id": " bot-1 "}, "self_approve_forbidden"),
        ({"category": "payment", "approval_id": "  ",
          "approver_id": "owner"}, "approval_required"),
    ]
    for payload, reason in cases:
        assert _reason(d.handle(_frame("tool.execute", payload))) \
            == reason, payload
    assert ran == []


def test_result_cross_space_or_employee_refused_whole():
    for result in ({"space_id": "space-2"},
                   {"x": [{"employee_id": "bot-2"}]},
                   {"args": {"targetSpaceId": "space-2"}}):
        d = _dispatcher({"budget.check": lambda req, r=result: r})
        assert d.handle(_frame("budget.check"))["ok"] is False, result


def test_replayed_frame_id_executes_once():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    frame = _frame("tool.execute", {"category": "read"}, id="hc-replay")
    assert d.handle(frame)["ok"] is True
    assert _reason(d.handle(dict(frame))) == "frame_replayed"
    assert len(ran) == 1
    # Concurrent duplicates: exactly one execution wins.
    ran.clear()
    d = _dispatcher({"tool.execute": lambda req: (
        time.sleep(0.2), ran.append(req), {})[2]})
    results = []
    threads = [threading.Thread(target=lambda: results.append(
        d.handle(_frame("tool.execute", {"category": "read"},
                        id="hc-race")))) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(1 for r in results if r["ok"]) == 1
    assert len(ran) == 1


def test_budget_check_then_act_serialized_for_spend_kinds():
    # Checker allows only while nothing has spent; the handler
    # records spend at completion. Parallel proposals must not
    # all pass the gate before any spend lands.
    spent = {"n": 0}
    ran = []

    def handler(req):
        time.sleep(0.2)
        spent["n"] += 1
        ran.append(req)
        return {}

    d = _dispatcher({"tool.execute": handler},
                    budget_checker=lambda req: spent["n"] == 0)
    results = []
    threads = [threading.Thread(target=lambda: results.append(
        d.handle(_frame("tool.execute", {"category": "read"}))))
        for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(1 for r in results if r["ok"]) == 1
    assert len(ran) == 1
    assert spent["n"] == 1


def test_deep_or_cyclic_payload_and_result_refused_not_raised():
    ran = []
    d = _dispatcher({"tool.execute": lambda req: ran.append(req) or {}})
    deep = cur = {}
    for _ in range(5000):
        cur["a"] = {}
        cur = cur["a"]
    resp = d.handle(_frame("tool.execute",
                           {"category": "read", "x": deep}))
    assert _reason(resp) == "payload_too_large"
    cyclic = {"category": "read"}
    cyclic["self"] = cyclic
    resp = d.handle(_frame("tool.execute", cyclic))
    assert _reason(resp) == "payload_too_large"
    assert ran == []
    d = _dispatcher({"budget.check": lambda req: {"x": deep}})
    assert d.handle(_frame("budget.check"))["ok"] is False


def test_payload_snapshot_immune_to_caller_mutation_during_gates():
    seen = {}
    payload = {"category": "read"}

    def mutating_checker(req):
        payload["category"] = "payment"
        payload["api_key"] = "sk-x"
        payload["space_id"] = "space-2"
        return True

    d = _dispatcher(
        {"tool.execute": lambda req: seen.update(req["payload"]) or {}},
        budget_checker=mutating_checker)
    resp = d.handle(_frame("tool.execute", payload))
    assert resp["ok"] is True
    assert seen == {"category": "read"}


def test_audit_and_error_frame_sanitize_untrusted_id_and_kind():
    events = []
    d = _dispatcher(audit=events.append)
    resp = d.handle(_frame(kind={"x": "y" * 5000}, id={"bad": 1}))
    assert resp["ok"] is False
    assert resp["id"] is None
    assert events[0]["id"] is None
    assert events[0]["kind"] is None
    resp = d.handle(_frame(id="x" * 5000))
    assert _reason(resp) == "frame_invalid"
    assert len(resp["id"]) <= 128
    assert len(events[-1]["id"]) <= 128
