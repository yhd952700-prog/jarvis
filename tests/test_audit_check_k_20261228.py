from src.common.audit_value import (
    token_or_none, audit_principal_or_none, text_or_none,
    message_or_none, details_copy_or_none, export_redact_or_none,
    projection_redact, trail_details_or_none, stats_breakdown,
    stats_principals, approval_status_or_none, sync_level_or_none)

def test_token_synonym_namespace_leet_wrapped():
    for v in ["account:alice", "person:alice", "identity:alice",
              "operator:alice", "sender:alice", "author:alice",
              "manager:alice", "staff:alice", "worker:alice",
              "guest:alice", "viewer:alice", "human密alice",
              "role😀alice", "nu11", "n0ne", "undef1ned",
              "gl0bal_legacy", "[alice]", "alice•", "alice。",
              "passw0rd"]:
        assert token_or_none(v) is None, v
    for v in ["alice", "café", "llama3:8b", "read:docs",
              "mary-ann", "AT&T", "auth.login", "user.created",
              "alice@example.com", "token_count", "author",
              "password-manager", "magic_link", "*"]:
        assert token_or_none(v) == v, v
    assert audit_principal_or_none("human:alice") == "human:alice"
    assert audit_principal_or_none("account:alice") is None

def test_text_message_labelled_pii():
    for v in ["身份证号-110101199001011234",
              "magic_link-abc123xyz",
              "bank_account-6222021234567890", "pin code 1234",
              "my pin is 1234", "credit-score-750", "信用分 750",
              "passw0rd"]:
        assert text_or_none(v) is None, v
        assert message_or_none(v) == "[redacted]", v
    assert text_or_none("token count 5") == "token count 5"
    assert text_or_none("password manager notes") == \
        "password manager notes"
    assert text_or_none("alice@example.com") == "alice@example.com"
    assert message_or_none("hello\nworld") == "hello\nworld"

def test_details_export_projection_bank_pin_keys_values():
    for d in [{"bank_account": "6222021234567890"},
              {"voter_id": "v1"}, {"credit_score": 750},
              {"magic_link": "abc"}, {"passw0rd": "x"}]:
        key = next(iter(d))
        assert export_redact_or_none(d) == {key: "[redacted]"}, d
        assert projection_redact(d) == {key: "[redacted]"}, d
        trail = trail_details_or_none(d)
        assert trail == {key: "[redacted]"}, d
    assert details_copy_or_none(
        {"note": "magic_link-abc123xyz"}) is None
    assert trail_details_or_none(
        {"note": "pin code 1234", "ok": 1}) == \
        {"note": "[redacted]", "ok": 1}
    assert export_redact_or_none(
        {"note": "pin code 1234"}) == {"note": "[redacted]"}
    assert projection_redact(
        {"note": "pin code 1234"}) == {"note": "[redacted]"}
    keep = {"author": "alice", "token_count": 3,
            "country_code": "HK"}
    assert export_redact_or_none(keep) == keep
    assert projection_redact(keep) == keep

def test_shadow_duplicate_keys_and_stats():
    dup = {"author": "alice", "4uthor": "mallory"}
    assert details_copy_or_none(dup) is None
    assert export_redact_or_none(dup) is None
    assert projection_redact(dup) == {"author": "alice"}
    assert stats_principals(["alice", "4lice", "alice"]) == ["alice"]
    assert stats_breakdown({"alice": 1, "4lice": 2}) == {"alice": 3}

def test_wrapped_leet_vocab_reads_true_word():
    assert approval_status_or_none("[approved]") == "approved"
    assert approval_status_or_none("appr0ved") == "approved"
    assert approval_status_or_none("approved。") == "approved"
    assert approval_status_or_none("garbage") is None
    assert sync_level_or_none("[FULL]") == "FULL"
    assert sync_level_or_none("fu11") == "FULL"
    assert sync_level_or_none("full") == "FULL"
    assert sync_level_or_none("garbage") is None
