"""refusal-check 2026-12-28: refusal reason/kind/stage shapes."""
from src.common.document_value import judged_document_refusal_params
from src.common.sandbox_value import (
    sandbox_blocked_reason_or_invalid,
    sandbox_refusal_reason_or_none,
)
from src.dual_engine.security import SecurityRefusalError, unwrap_response


class EvilStr(str):
    def __bool__(self):
        raise RuntimeError("bool hook")


class EvilDict(dict):
    def __contains__(self, key):
        raise RuntimeError("contains hook")

    def get(self, key, default=None):
        raise RuntimeError("get hook")


def test_refusal_reason_exact_ascii_token():
    assert sandbox_refusal_reason_or_none("network_denied") == "network_denied"
    assert sandbox_refusal_reason_or_none("ｎetwork_denied") == "network_denied"
    assert sandbox_refusal_reason_or_none(EvilStr("denied")) is None
    assert sandbox_refusal_reason_or_none("ßeta_denied") is None
    assert sandbox_refusal_reason_or_none("sk_" + "live_" + "1234567890abcdef") is None
    assert sandbox_refusal_reason_or_none("denied_") is None
    assert sandbox_refusal_reason_or_none("denied__now") is None
    assert sandbox_refusal_reason_or_none("_denied") is None


def test_blocked_reason_judged_text():
    assert sandbox_blocked_reason_or_invalid(
        {"reason": "bind to /etc denied"}) == "bind to /etc denied"
    assert sandbox_blocked_reason_or_invalid({"reason": None}) is None
    assert sandbox_blocked_reason_or_invalid(
        {"reason": "sk-1234567890abcdef"}) == "invalid_verdict"
    assert sandbox_blocked_reason_or_invalid(
        {"reason": "denied\u202eevil"}) == "invalid_verdict"
    assert sandbox_blocked_reason_or_invalid(
        {"reason": EvilStr("denied")}) == "invalid_verdict"
    assert sandbox_blocked_reason_or_invalid(
        EvilDict(reason="denied")) == "invalid_verdict"
    assert sandbox_blocked_reason_or_invalid({}) == "invalid_verdict"


def test_unwrap_kind_judged_token():
    def unwrap(kind):
        return unwrap_response({"ok": False, "error": {
            "name": "SandboxSecurityError", "message": "denied",
            "reason": "network_denied", "kind": kind}})

    for bad in ("sk-1234567890abcdef", "bind\u202eevil", EvilStr("bind")):
        try:
            unwrap(bad)
        except SecurityRefusalError as exc:
            assert exc.kind is None
        else:
            raise AssertionError("refusal expected")
    try:
        unwrap("bind_target")
    except SecurityRefusalError as exc:
        assert exc.kind == "bind_target"
        assert exc.reason == "network_denied"


def test_document_refusal_stage_token():
    assert judged_document_refusal_params(
        {"stage": "flag_probe"}) == {"stage": "flag_probe"}
    assert judged_document_refusal_params({"stage": "___"}) == {}
    assert judged_document_refusal_params({"stage": "sk_live_12" + "34567890ab"}) == {}
    assert judged_document_refusal_params({"stage": "load_"}) == {}
