"""leak-check guards: docs/LEAK-CHECK-20261226.md"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    contains_secret,
    leak_violations,
    pii_violations,
    redact_pii_obj,
    redact_pii_text,
    redact_secrets,
    redact_text,
)


def test_basic_and_digest_credentials_redacted_and_scanned():
    basic = "auth Basic dXNlcjpwYXNzd29yZA=="
    assert "dXNlcjpwYXNzd29yZA" not in redact_text(basic)
    assert scan_text(basic)
    assert leak_violations(redact_text(basic)) == []
    digest = (
        'Authorization: Digest username="alice", realm="x", '
        'nonce="abc123nonce", response="0123456789abcdef0123456789abcdef"'
    )
    out = redact_text(digest)
    assert "0123456789abcdef" not in out and "alice" not in out
    assert scan_text(digest)
    assert leak_violations(out) == [] and scan_text(out) == {}


def test_private_key_truncated_and_lowercase():
    truncated = "-----BEGIN " + "RSA PRIVATE KEY-----\nMIIEsecretline1234567890\nmore"
    out = redact_text(truncated)
    assert "MIIEsecretline" not in out
    lower = (
        "-----begin " + "private key-----\nMIIEsecretline1234567890\n"
        + "-----end " + "private key-----"
    )
    out = redact_text(lower)
    assert "MIIEsecretline" not in out
    assert leak_violations(lower)
    assert leak_violations(out) == []


def test_shape_inputs_do_not_crash_or_repr_leak():
    assert leak_violations(b"password=hunter2secret")
    assert leak_violations(["password=hunter2secret"]) == ["不可扫描"]
    assert contains_secret(123) is True
    assert pii_violations(["13800138000"]) == ["不可扫描"]
    assert "hunter2secret" not in redact_text(b"password=hunter2secret")
    assert redact_text(["password=hunter2secret"]) == ""
    assert redact_text(None) == "" and redact_text(123) == ""


def test_redact_secrets_nested_and_key_vocabulary():
    out = redact_secrets({
        "outer": {"api_key": "plainsecret123"},
        "note": "token is sk-abcdefghijklmnop1234",
        "authorization": "Bearer abcdefghijklmnop",
        "cookie": "session=abc123secret",
        "credential": "plaincred123",
        "monkey": "banana",
        "items": [{"password": "hunter2secret"}],
    })
    blob = repr(out)
    for secret in ("plainsecret123", "sk-abcdefghijklmnop1234",
                   "abcdefghijklmnop", "abc123secret", "plaincred123",
                   "hunter2secret"):
        assert secret not in blob
    assert out["monkey"] == "banana"
    assert redact_secrets([("api_key", "x")]) == {}
    assert redact_secrets({123: "v", "ok": 1}) == {"ok": 1}
    assert redact_secrets("api_key=x") == {}


def test_pii_spaced_phone_and_obj_secrets():
    for text in ("call 138 0013 8000 now", "call +86 138-0013-8000 now"):
        assert "138" not in redact_pii_text(text)
        assert pii_violations(text) == ["电话"]
    out = redact_pii_obj({
        "api_key": "plainsecret123",
        "13800138000": "x",
        "nested": {"password": "hunter2secret"},
        "b": b"13800138000",
        "s": {"13800138000"},
    })
    blob = repr(out)
    assert "plainsecret123" not in blob and "hunter2secret" not in blob
    assert "13800138000" not in blob
    cyc = {}
    cyc["self"] = cyc
    assert redact_pii_obj(cyc)  # no RecursionError
