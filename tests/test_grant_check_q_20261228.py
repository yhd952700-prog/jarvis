"""Grant check q guards (2026-12-28).

Synonym-namespace second identities, bank/pin/ssh labelled
values, and leet shadow duplicates in grant collections rode
beside the mascot/owner faces that already refused them.
"""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_ids_or_none, grant_reason_or_none,
    stored_grant_ids)


def test_synonym_namespace_identity_refused():
    for stem in ("account", "person", "identity", "contact",
                 "operator", "sender", "author", "creator",
                 "approver", "reviewer", "manager", "leader",
                 "staff", "worker"):
        assert grant_id_or_none(f"{stem}:alice") is None
    assert grant_id_or_none("account\u5bc6alice") is None
    assert grant_id_or_none("person\U0001f600alice") is None
    assert grant_id_or_none("read:docs") == "read:docs"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert grant_id_or_none("caf\u00e9") == "caf\u00e9"


def test_bank_pin_ssh_labelled_refused():
    for bad in ("bank_account-123456789",
                "account_number-123456789",
                "national_id-123456789",
                "ssh_key-abcdef123456"):
        assert grant_id_or_none(bad) is None
    for bad in ("my pin is 1234", "bank_account: 123456789",
                "account number 123456789",
                "ssh_key-abcdef123456"):
        assert grant_reason_or_none(bad) is None
        assert consent_evidence_or_none(bad, 200) is None
    assert grant_reason_or_none("pin count is 3") == \
        "pin count is 3"
    assert grant_reason_or_none("bank account explained") == \
        "bank account explained"
    assert grant_reason_or_none("Weekly report") == \
        "Weekly report"
    assert grant_id_or_none("token_count") == "token_count"
    assert grant_id_or_none("author") == "author"
    assert grant_id_or_none("magic_link") == "magic_link"


def test_leet_shadow_collection_one_identity():
    assert grant_ids_or_none(["alice", "4lice"]) == ["alice"]
    assert grant_ids_or_none(["4lice", "alice"]) == ["4lice"]
    assert consent_map_or_empty(
        {"alice": True, "4lice": True}) == {"alice": True}
    assert stored_grant_ids(["alice", "4lice", "bob"]) == \
        ["alice", "bob"]
    # Separator spellings without leet stay distinct grants.
    assert grant_ids_or_none(["mary-ann", "maryann"]) == \
        ["mary-ann", "maryann"]
    assert grant_ids_or_none(["alice", "Alice"]) == ["alice"]


def test_garbage_prefix_no_mask():
    rows = [f"account:bad{i}" for i in range(10001)] + ["alice"]
    assert stored_grant_ids(rows) == ["alice"]
    rows = [f"bank_account-{100000000 + i}"
            for i in range(10001)] + ["alice"]
    assert stored_grant_ids(rows) == ["alice"]
