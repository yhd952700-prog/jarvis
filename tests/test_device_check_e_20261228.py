"""Device-check-e guards: synonym/non-ASCII namespace and
leet-reserved identity, labelled PII riding text/audit/pair,
bare email refused, bank/pin + leet-shadow audit keys,
wrapped URL segment, garbage-prefix hiding."""
from src.common import device_value as dv


def test_identity_second_spellings_refuse():
    for bad in ("account:alice", "person:alice", "human密alice",
                "role😀alice", "nu11", "n0ne", "undef1ned",
                "gl0bal_legacy", "magic_link-abc123xyz",
                "passw0rd", "bank_account-12345678"):
        assert dv.principal_or_empty(bad) == "", bad
    for keep in ("alice", "café", "Alice Smith", "llama3:8b",
                 "read:docs", "mary-ann", "device-1"):
        assert dv.principal_or_empty(keep) == keep, keep
    assert dv.clean_id_list(["alice", "4lice", "ALICE", "bob"]) == ["alice", "bob"]
    rows = dv.judged_bindings([
        {"agent_id": "alice", "space_id": "s1", "bound_by": "bob"},
        {"agent_id": "4lice", "space_id": "s2", "bound_by": "eve"}])
    assert [r["agent_id"] for r in rows] == ["alice"]


def test_labelled_text_refuses_bare_email_keeps():
    for bad in ("magic_link-abc123xyz", "bank_account-12345678",
                "pin code 1234", "信用分 750"):
        assert dv.entity_text(bad) == "", bad
        assert dv.audit_text(bad) == "", bad
    assert dv.pair_code_or_none("magic_link-abc123xyz") is None
    assert dv.entity_text("alice@example.com") == "alice@example.com"
    assert dv.audit_text("alice@example.com") == "alice@example.com"
    assert dv.entity_text("token count 5") == "token count 5"
    assert dv.entity_text("password manager") == "password manager"


def test_audit_details_sensitive_and_shadow_keys():
    out = dv.audit_details({
        "bank_account": "1", "pin_code": "2", "ssh_key": "3",
        "voter_id": "x", "credit_score": 750, "magic_link": "z",
        "passw0rd": "w", "author": "alice", "4uthor": "mallory",
        "count": 5, "country_code": "HK",
        "note": "magic_link-abc123xyz",
        "owner": "alice@example.com"})
    assert out == {"author": "alice", "count": 5,
                   "country_code": "HK",
                   "owner": "alice@example.com"}


def test_snapshot_url_wrapped_segment_refuses():
    assert dv.snapshot_urls([
        "https://example.com/[alice]",
        "https://example.com/?magic_link=abc123xyz",
        "http://[::1]:8080/x",
        "http://127.0.0.1:8080/x"]) == [
        "http://[::1]:8080/x", "http://127.0.0.1:8080/x"]


def test_garbage_prefix_does_not_hide_true_rows():
    ids = dv.clean_id_list(
        ["account:x%d" % i for i in range(1001)] + ["alice"])
    assert ids == ["alice"]
    rows = dv.judged_bindings(
        [{"agent_id": "account:x%d" % i} for i in range(300)]
        + [{"agent_id": "alice"}])
    assert [r["agent_id"] for r in rows] == ["alice"]
    out = dv.audit_details(
        {"bank_account_%d" % i: "x" for i in range(40)}
        | {"author": "alice"})
    assert out == {"author": "alice"}
