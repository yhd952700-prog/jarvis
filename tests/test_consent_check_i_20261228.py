"""Consent-check-i 20261228: colon/encoded/leading-mark shadows."""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    consent_scope_or_none, grant_id_or_none, grant_reason_or_none)


def test_colon_shadow_identities_refused():
    for bad in ("CON:ads", "con:ads", "nul:stream", "alice::$DATA",
                "a::b", "alice:", ":alice", "alice: ads",
                "alice :ads"):
        assert grant_id_or_none(bad) is None, bad
    assert consent_scope_or_none(["CON:ads"]) is None
    assert consent_map_or_empty({"alice::$DATA": True}) == {}
    # Model colon / version dot / email / spaced purpose keep.
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("1.0") == "1.0"
    assert grant_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert grant_id_or_none("marketing emails") == \
        "marketing emails"


def test_percent_encoded_shadow_identities_refused():
    for bad in ("alice%3aads", "%2e%2e%2falice", "alice%2fbob",
                "alice%5cbob", "alice%00bob", "alice%0abob",
                "human%3aalice", "agent%3aalice", "CON%3aads",
                "%252e%252e%252falice"):
        assert grant_id_or_none(bad) is None, bad
    # A bare percent in prose is not an encoding.
    assert grant_id_or_none("100% coverage") == "100% coverage"


def test_leading_combining_mark_refused():
    assert grant_id_or_none("\u0301alice") is None
    assert grant_reason_or_none("\u0301ok") is None
    assert consent_evidence_or_none("\u0301Mozilla", 1024) is None
    # Composed accents keep.
    assert grant_id_or_none("café") == "café"
    assert grant_reason_or_none("café ok") == "café ok"
