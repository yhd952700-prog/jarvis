"""Profile-check-i: synonym namespace identity, dot/slash and
leet labelled values, pin-is labelled value (2026-12-28)."""
from src.common import profile_value as pv


def test_synonym_namespace_identity_refused():
    for bad in ("account:alice", "person:alice", "identity:alice",
                "contact:alice", "operator:alice", "sender:alice",
                "author:alice", "creator:alice", "approver:alice",
                "reviewer:alice", "manager:alice", "leader:alice",
                "staff:alice", "worker:alice", "account密alice",
                "worker😀alice"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.registry_or_none("space_id", bad) is None, bad
        assert pv.registry_or_none("department", bad) is None, bad
    assert pv.profile_or_none("name", "Alice Smith") == "Alice Smith"
    assert pv.profile_or_none("name", "AT&T") == "AT&T"
    assert pv.profile_or_none("name", "read:docs") == "read:docs"
    assert pv.registry_or_none("model_id", "llama3:8b") == "llama3:8b"
    assert pv.profile_or_none(
        "name", "alice@example.com") == "alice@example.com"
    assert pv.registry_or_none(
        "department", "sales, ops / R&D") == "sales, ops / R&D"
    assert pv.registry_or_none(
        "department", "Team: Alpha") == "Team: Alpha"


def test_dot_slash_leet_labelled_values_refused():
    for bad in ("magic.link.abc123456789",
                "magic/link/abc123456789",
                "credit.sc0re.750",
                "bank.acc0unt.12345678",
                "magic_1ink-abc123456789",
                "credit_sc0re-750",
                "bank_acc0unt-12345678",
                "pin.code.1234",
                "信用分.750"):
        assert pv.profile_or_none("job", bad) is None, bad
        assert pv.profile_or_none("personality", bad) is None, bad
        assert pv.profile_or_none("accessory", bad) is None, bad
        assert pv.profile_for_prompt("job", bad) == "", bad
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{bad}/avatar") == "", bad
    assert pv.profile_or_none(
        "job", "Accuracy is excellent (0.85)") \
        == "Accuracy is excellent (0.85)"
    assert pv.profile_or_none(
        "job", "version 1.2.3 notes") == "version 1.2.3 notes"
    assert pv.profile_or_none(
        "job", "docs/guide writer") == "docs/guide writer"
    assert pv.profile_or_none(
        "job", "credit score explained") == "credit score explained"
    assert pv.profile_or_none(
        "job", "bank account explained") == "bank account explained"


def test_pin_is_labelled_value_refused():
    assert pv.profile_or_none("job", "my pin is 1234") is None
    assert pv.profile_for_prompt("job", "my pin is 1234") == ""
    assert pv.profile_or_none("job", "pin count") == "pin count"
