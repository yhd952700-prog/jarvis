"""definition-check-c guards: residual shapes fail closed / read true."""
import pytest

from src.common.definition_value import (
    clean_definition_outcome, clean_message_params, definition_details,
    definition_flag, judged_enum)
from src.errors.error_codes import (
    ErrorCategory, ErrorCodeRegistry, ErrorDefinition, ErrorSeverity)

SECRET = "SECRET-token-xyz"
REAL_SECRET = "sk-" + "a" * 32


def _good(code="A_CODE", severity=ErrorSeverity.HIGH):
    return ErrorDefinition(code=code, category=ErrorCategory.AUTH,
                           severity=severity)


def test_labelled_space_token_secret_values_dropped_everywhere():
    payload = {
        "note": "my pin is 1234", "note2": "teacher account:alice",
        "note3": "team nu11", "note4": REAL_SECRET,
        "nested": {"note": "magiclink" + SECRET, "keep": 1},
        "items": ["my pin is 1234", "ok", "teacher account:alice",
                  REAL_SECRET],
        "author": "a", "model": "llama3:8b",
        "guide": "read:docs guide", "keep": "bank account explained",
        "tc": "token count 5",
    }
    for cleaned in (clean_message_params(payload),
                    definition_details(payload)):
        assert SECRET not in repr(cleaned)
        assert REAL_SECRET not in repr(cleaned)
        assert "1234" not in repr(cleaned)
        assert "teacher" not in repr(cleaned)
        assert cleaned["items"] == ["ok"]
        assert cleaned["nested"] == {"keep": 1}
        assert cleaned["author"] == "a"
        assert cleaned["model"] == "llama3:8b"
        assert cleaned["guide"] == "read:docs guide"
        assert cleaned["keep"] == "bank account explained"
        assert cleaned["tc"] == "token count 5"
    out = clean_definition_outcome({
        "name": "flow",
        "variables": {"note": "my pin is 1234", "topic": "ok"},
        "nodes": [{"id": "n1", "label": "my pin is 1234",
                   "config": {"note": "teacher account:alice",
                              "keep": "token count 5"}}],
        "edges": [{"id": "e1", "note": REAL_SECRET}],
        "triggers": [{"type": "manual", "note": "team nu11"}],
    }, "owner", "creator")
    assert SECRET not in repr(out)
    assert "1234" not in repr(out)
    assert out["variables"] == {"topic": "ok"}
    assert "label" not in out["nodes"][0]
    assert out["nodes"][0]["config"] == {"keep": "token count 5"}
    assert out["edges"] == [{"id": "e1"}]
    assert out["triggers"] == [{"type": "manual"}]


def test_schema_version_judged_garbage_reads_one():
    for raw in ("garbage " + SECRET, ["x"], {"a": SECRET}, True,
                10 ** 30, None, 0, -1):
        out = clean_definition_outcome(
            {"schema_version": raw, "name": "flow"}, "o", "c")
        assert out["schema_version"] == 1
        assert SECRET not in repr(out)
    out = clean_definition_outcome(
        {"schema_version": 2, "name": "flow"}, "o", "c")
    assert out["schema_version"] == 2


def test_registry_mismatch_rows_read_empty_and_never_block():
    r = ErrorCodeRegistry()
    r._definitions = {"B_CODE": _good("A_CODE")}
    assert r.count == 0 and r.list_codes() == [] and r.to_dict() == {}
    assert r.get("A_CODE") is None and r.get("B_CODE") is None
    assert r.unregister("B_CODE") is False
    r.register(_good("A_CODE", ErrorSeverity.MEDIUM))
    assert r.list_codes() == ["A_CODE"]
    assert r.get("A_CODE").severity is ErrorSeverity.MEDIUM
    assert r.create_error("A_CODE").error_code == "A_CODE"
    for rows in ({"A_CODE": "junk"}, {"【A_CODE】": _good()}):
        r2 = ErrorCodeRegistry()
        r2._definitions = dict(rows)
        assert r2.count == 0
        r2.register(_good("A_CODE", ErrorSeverity.LOW))
        assert r2.list_codes() == ["A_CODE"]
        assert r2.get("A_CODE").severity is ErrorSeverity.LOW
    r3 = ErrorCodeRegistry()
    r3._definitions = {"A_CODE": "junk"}
    r3.register_many([_good("A_CODE"), _good("B_CODE")])
    assert r3.list_codes() == ["A_CODE", "B_CODE"]
    with pytest.raises(ValueError):
        r3.register(_good("a_code"))


def test_namespace_vocab_reads_true_word():
    assert judged_enum("account:high", ErrorSeverity) \
        is ErrorSeverity.HIGH
    assert judged_enum("severity:high", ErrorSeverity) \
        is ErrorSeverity.HIGH
    assert judged_enum("ErrorSeverity.HIGH", ErrorSeverity) \
        is ErrorSeverity.HIGH
    assert judged_enum("category:auth", ErrorCategory) \
        is ErrorCategory.AUTH
    assert judged_enum("account:garbage", ErrorSeverity) is None
    assert judged_enum("a:b:high", ErrorSeverity) is None
    assert judged_enum("high|critical", ErrorSeverity) is None
    assert definition_flag("enabled:true") is True
    assert definition_flag("flag:yes") is True
    assert definition_flag("enabled:false") is False
    assert definition_flag("enabled:garbage") is False


def test_placeholder_template_not_false_refused():
    d = ErrorDefinition(
        code="A_CODE", category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        message_template="Parameter '{name}' is invalid: {reason}")
    assert d.format_message(name="email", reason="bad format") == \
        "Parameter 'email' is invalid: bad format"
    for raw in ("teacher account:alice {x}", "my pin is 1234 {x}",
                REAL_SECRET + " {x}"):
        d2 = ErrorDefinition(
            code="A_CODE", category=ErrorCategory.AUTH,
            severity=ErrorSeverity.HIGH, message_template=raw)
        assert d2.message_template == "An error occurred"
