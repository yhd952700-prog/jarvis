"""compliance-check-g: overlay identity, bare-email identity,
leet vocab, stored namespace synonyms/variant separators,
leet shadow-duplicate keys, case-duplicate list entries."""
from enum import Enum

import pytest

from src.common.compliance_value import (
    compliance_details,
    compliance_exact_enum,
    compliance_exact_id,
    compliance_exact_str_list,
    compliance_exact_text_dict,
    compliance_exact_text_or_none,
    compliance_identity_or_none,
    compliance_priority,
    compliance_risk_level,
    compliance_stored_identity_key,
)


class _Status(Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING = "pending"


def test_overlay_identity_refused():
    assert compliance_identity_or_none("a\u0336lice") is None
    assert compliance_exact_id("a\u0336lice") is None
    assert compliance_identity_or_none("cafe\u0301") == "café"
    assert compliance_identity_or_none("mary-ann") == "mary-ann"


def test_bare_email_identity_kept():
    assert compliance_identity_or_none(
        "alice@example.com") == "alice@example.com"
    assert compliance_stored_identity_key(
        "agent:alice@example.com") == "alice@example.com"
    assert compliance_exact_text_or_none(
        "contact alice@example.com") is None


def test_leet_vocab_reads_true_word():
    assert compliance_priority("h1gh") == "high"
    assert compliance_priority("cr1tical") == "critical"
    assert compliance_priority("l0w") == "low"
    assert compliance_risk_level("h1gh") == "high"
    assert compliance_risk_level("m3dium") == "medium"
    assert compliance_exact_enum("appr0ved", _Status) is _Status.APPROVED
    assert compliance_exact_enum("r3jected", _Status) is _Status.REJECTED
    assert compliance_priority("garbage") == "medium"
    assert compliance_risk_level("garbage") is None
    assert compliance_exact_enum("garbage", _Status) is None


def test_stored_namespace_synonyms_resolve():
    for stored in ("subject:alice", "login:alice", "chief:alice",
                   "human•alice", "agent•alice", "agent：alice",
                   "4gent:alice", "[agent]:alice"):
        assert compliance_stored_identity_key(stored) == "alice", stored
    assert compliance_stored_identity_key("team-a") == "team-a"
    assert compliance_stored_identity_key("[alice]") == "alice"


def test_leet_shadow_duplicate_keys_refused():
    with pytest.raises(ValueError):
        compliance_details({"name": "alice", "n4me": "bob"})
    assert compliance_exact_text_dict(
        {"name": "alice", "n4me": "bob"}) is None
    assert compliance_details(
        {"author": "alice", "token_count": 3}) == {
            "author": "alice", "token_count": 3}


def test_str_list_case_duplicates_one_entry():
    assert compliance_exact_str_list(
        ["Alice", "alice", "ALICE", "bob"]) == ["Alice", "bob"]
    assert compliance_exact_str_list(["CC6.1", "cc6.1"]) == ["CC6.1"]
