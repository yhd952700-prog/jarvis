"""Consent-check-k 20261228: entity/injection/C1 shadows."""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    consent_scope_or_none, grant_id_or_none, grant_reason_or_none)


def test_named_entity_identities_refused():
    for bad in ("alice&sol;bob", "alice&colon;ads",
                "alice&commat;bob", "alice&Tab;bob",
                "alice&NewLine;bob", "alice&semi;bob",
                "alice&verbar;bob", "alice&period;bob",
                "caf&eacute;", "alice&lpar;bob",
                "alice&copybob", "alice&ampbob"):
        assert grant_id_or_none(bad) is None, bad
    assert consent_scope_or_none(["alice&sol;bob"]) is None
    assert consent_map_or_empty({"alice&colon;ads": True}) == {}
    # Bare ampersand prose / unknown entity keep.
    assert grant_id_or_none("fish & chips") == "fish & chips"
    assert grant_id_or_none("alice&unknownbob") == \
        "alice&unknownbob"
    assert grant_id_or_none("AT&T") == "AT&T"


def test_injection_separator_identities_refused():
    for bad in ("alice;bob", "alice|bob", "alice<bob",
                "alice>bob", "alice?bob", "alice#bob",
                "alice,bob"):
        assert grant_id_or_none(bad) is None, bad
    assert consent_scope_or_none(["alice;bob"]) is None
    assert consent_map_or_empty({"alice|bob": True}) == {}
    # Ordinary identity punctuation keeps.
    assert grant_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("o'brien") == "o'brien"
    assert grant_id_or_none("marketing emails") == \
        "marketing emails"


def test_c1_controls_refused_in_reason_and_evidence():
    for code in (0x80, 0x85, 0x9b, 0x9f):
        bad = "ok" + chr(code) + "x"
        assert grant_reason_or_none(bad) is None, hex(code)
        assert consent_evidence_or_none(bad, 1024) is None, \
            hex(code)
    assert grant_reason_or_none("café ok") == "café ok"
    assert consent_evidence_or_none("Mozilla/5.0", 1024) == \
        "Mozilla/5.0"
    assert consent_evidence_or_none("192.168.1.1", 1024) == \
        "192.168.1.1"
