"""Org check residual guards 2026-12-28 (org-check-c).

Synonym/non-ASCII namespace, leet-reserved, wrapped and
variant-separator org ids posed beside the bare identity;
labelled bank/pin/PII rode title/label; bare email read
secret-shaped and refused; wrapped/leet kind/subject read
the fallback enum.
"""


def test_org_id_no_synonym_second_identity():
    from src.common.org_value import org_id, org_space_input
    for bad in (
            "account:alice", "person:alice", "identity:alice",
            "contact:alice", "operator:alice", "sender:alice",
            "author:alice", "creator:alice", "approver:alice",
            "reviewer:alice", "manager:alice", "leader:alice",
            "staff:alice", "worker:alice", "4ccount:alice",
            "human密alice", "role\U0001f600alice", "account密alice",
            "nu11", "n0ne", "undef1ned", "gl0bal_legacy",
            "[alice]", "alice•", "alice。", "alice•bob",
            "alice⁄bob", "bank_account-123456",
            "magic_link-abc123", "passw0rd"):
        assert org_id(bad) == "", bad
        assert org_space_input(bad) == "", bad
    for good in ("alice", "café", "llama3:8b", "read:docs",
                 "mary-ann", "alice密bob", "alice@example.com"):
        assert org_id(good) == good, good


def test_org_enum_shadow_reads_true_word():
    from src.common.org_value import org_kind, org_subject_type
    assert org_kind("[team]") == "team"
    assert org_kind("t34m") == "team"
    assert org_kind("team。") == "team"
    assert org_kind("business-unit") == "business_unit"
    assert org_kind("business unit") == "business_unit"
    assert org_subject_type("[human]") == "human"
    assert org_subject_type("hum4n") == "human"
    assert org_kind("garbage") == "department"
    assert org_subject_type("garbage") == "employee"
    assert org_kind("team") == "team"
    assert org_subject_type("employee") == "employee"


def test_org_title_label_no_labelled_pii():
    from src.common.org_value import (
        org_label_or_none, org_title_or_none)
    for bad in (
            "bank_account-123456", "pin code 1234",
            "my pin is 1234", "magic_link-abc123",
            "credit-score-750", "信用分 750", "passw0rd",
            "magic.link.abc123"):
        assert org_title_or_none(bad) is None, bad
        assert org_label_or_none(bad) is None, bad
    for good in ("Sales Team", "token count 5",
                 "password manager", "bank account explained",
                 "pin count is 3", "alice@example.com"):
        assert org_title_or_none(good) == good, good
        assert org_label_or_none(good) == good, good


def test_org_email_bare_keeps_labelled_refused():
    from src.common.org_value import org_email_input
    assert org_email_input("alice@example.com") == \
        "alice@example.com"
    assert org_email_input("Alice@EXAMPLE.com.") == \
        "Alice@example.com"
    for bad in ("bank_account-123456@example.com",
                "magic_link-abc123@example.com",
                "passw0rd@example.com",
                "account:alice@example.com"):
        assert org_email_input(bad) is None, bad
