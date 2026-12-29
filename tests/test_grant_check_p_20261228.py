"""Grant check p (2026-12-28): overlay-mark identity, variant
dot/colon table gaps, case-duplicate collections, garbage prefix.

Combining overlay/strike marks (a + U+0336 + lice) rode grant
identity/reason/evidence beside the bare name while principal/
actor/approval faces already refused them; bullet/dot operators
and Syriac/Samaritan/Mongolian dot-colon variants missed the
catalog variant table every delegating face shares; alice/Alice/
ALICE rode one grant list/map as three grants; distinct overlay/
variant-dot garbage rows ate the judged-row cap and hid the real
grant after them.  Legit mary-ann/alice.bob/model/café/Alice Smith
spellings keep, single identity keeps its case.
"""
from src.common.grant_value import (
    actor_or_none, consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_ids_or_none, grant_reason_or_none,
    stored_grant_ids)


def test_overlay_mark_identity_reason_evidence_refused():
    for bad in ("a\u0336lice", "a\u0338lice", "al\u0305ice",
                "alice\u0336", "a\u0332lice"):
        assert grant_id_or_none(bad) is None, bad
        assert grant_reason_or_none(bad + " approved") is None, bad
        assert consent_evidence_or_none(bad, 1024) is None, bad
    assert stored_grant_ids(["a\u0336lice", "bob"]) == ["bob"]
    assert consent_map_or_empty(
        {"a\u0336lice": True, "bob": True}) == {"bob": True}


def test_variant_dot_colon_table_gaps_refused():
    for bad in ("alice\u2219bob", "alice\u22c5bob",
                "alice\u0702bob", "alice\u0703bob",
                "alice\u0704bob", "alice\u0830bob",
                "alice\u180abob"):
        assert grant_id_or_none(bad) is None, bad
    assert stored_grant_ids(["alice\u2219bob", "bob"]) == ["bob"]


def test_case_duplicate_collections_one_grant():
    assert grant_ids_or_none(["alice", "Alice", "ALICE"]) == ["alice"]
    assert stored_grant_ids(["Alice", "alice", "bob"]) == \
        ["Alice", "bob"]
    assert consent_map_or_empty(
        {"alice": True, "Alice": True, "bob": True}) == \
        {"alice": True, "bob": True}
    # A single identity keeps its case (grant-check-i定版).
    assert actor_or_none("Alice Smith") == "Alice Smith"
    assert grant_id_or_none("Alice") == "Alice"


def test_overlay_variant_garbage_prefix_does_not_hide_grant():
    for shape in ("a\u0336lice", "alice\u2219bob"):
        rows = [shape + str(i) for i in range(10001)]
        assert stored_grant_ids(rows + ["bob"]) == ["bob"], shape
        consent = consent_map_or_empty(
            {row: True for row in rows} | {"bob": True})
        assert consent == {"bob": True}, shape


def test_legit_spellings_keep():
    assert grant_id_or_none("mary-ann") == "mary-ann"
    assert grant_id_or_none("alice.bob") == "alice.bob"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("marketing emails") \
        == "marketing emails"
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("cafe\u0301") == "café"
    assert grant_id_or_none("AT&T") == "AT&T"
    assert grant_reason_or_none("café approved") == "café approved"
    assert grant_reason_or_none("password manager tips") \
        == "password manager tips"
    assert consent_evidence_or_none("Mozilla/5.0", 1024) \
        == "Mozilla/5.0"
