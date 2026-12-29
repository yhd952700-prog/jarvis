"""definition-check-b guards: residual shapes fail closed / read true."""
import pytest

from src.common.definition_value import (
    clean_definition_outcome, clean_message_params, definition_details,
    judged_enum)
from src.errors.error_codes import (
    ErrorCategory, ErrorCodeRegistry, ErrorDefinition, ErrorSeverity,
    JarvisErrorCodeError)

SECRET = "SECRET-token-xyz"


def _good(code="A_CODE"):
    return ErrorDefinition(code=code, category=ErrorCategory.AUTH,
                           severity=ErrorSeverity.HIGH)


def test_wrapped_leet_enum_reads_true_word():
    for raw in ("[HIGH]", "h1gh", "HIGH。", "«high»"):
        assert judged_enum(raw, ErrorSeverity) is ErrorSeverity.HIGH
    for raw in ("«auth»", "4uth", "[AUTH]"):
        assert judged_enum(raw, ErrorCategory) is ErrorCategory.AUTH
    assert judged_enum("garbage", ErrorSeverity) is None
    d = ErrorDefinition(code="X_CODE", category="[auth]", severity="h1gh")
    assert d.category is ErrorCategory.AUTH
    assert d.severity is ErrorSeverity.HIGH
    e = JarvisErrorCodeError("X_CODE", category="4uth", severity="[high]")
    assert e.category is ErrorCategory.AUTH
    assert e.severity is ErrorSeverity.HIGH


def test_synonym_leet_sensitive_keys_dropped_everywhere():
    payload = {"magic_link": SECRET, "passw0rd": SECRET,
               "invite_code": SECRET, "reset_code": SECRET,
               "author": "a", "4uthor": "b", "token_count": 3,
               "nested": {"session_token": SECRET, "keep": 1}}
    for cleaned in (clean_message_params(payload),
                    definition_details(payload)):
        assert SECRET not in repr(cleaned)
        assert cleaned["author"] == "a"
        assert "4uthor" not in cleaned
        assert cleaned["token_count"] == 3


def test_outcome_deep_secret_and_garbage_judged():
    out = clean_definition_outcome({
        "name": "flow", "description": "magic_link " + SECRET,
        "enabled": "[true]",
        "variables": {"magic_link": SECRET, "topic": "ok"},
        "nodes": [{"id": "n1", "config": {"api_key": SECRET,
                                           "magic_link": SECRET,
                                           "keep": 1}}],
        "edges": [{"id": "e1", "api_key": SECRET}],
        "triggers": [{"type": "manual", "token": SECRET}],
    }, "owner", "creator")
    assert SECRET not in repr(out)
    assert out["variables"] == {"topic": "ok"}
    assert out["nodes"][0]["config"] == {"keep": 1}
    assert out["enabled"] is True
    assert out["description"] == ""


def test_case_duplicate_code_one_identity_wrapped_lookup():
    r = ErrorCodeRegistry()
    r.register(_good("A_CODE"))
    with pytest.raises(ValueError):
        r.register(_good("a_code"))
    assert r.count == 1 and r.list_codes() == ["A_CODE"]
    assert r.get("[A_CODE]") is not None
    assert r.has("A_CODE。") is True
    assert r.create_error("[A_CODE]").error_code == "A_CODE"
    r2 = ErrorCodeRegistry()
    with pytest.raises(ValueError):
        r2.register_many([_good("B_CODE"), _good("b_code")])
    assert r2.count == 0


def test_tampered_evil_dict_rows_never_crash_or_echo():
    class Evil(dict):
        def items(self):
            raise RuntimeError(SECRET)
    r = ErrorCodeRegistry()
    r.register(_good("B_CODE"))
    r._definitions = Evil(r._definitions)
    assert r.count == 0 and r.list_codes() == [] and r.to_dict() == {}
    assert r.get("B_CODE") is None and r.has("B_CODE") is False
    assert SECRET not in repr(r.list_codes())
