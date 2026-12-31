"""Grant check n (2026-12-28): garbage-prefix masking + filler text.

Distinct garbage rows (filler/entity/encoded/PUA/trailing-dot/
ADS/homoglyph/reserved/secret spellings) ate the judged-row cap
in stored consent maps / authorized lists and hid the real
grant after them; filler glyphs rode grant reason/evidence as
invisible shadow text.  Legit human:/fullwidth/café/model/
spaced-purpose spellings keep folding to the one identity.
"""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_reason_or_none, stored_grant_ids)

GARBAGE = [
    lambda i: f"alice{i}\u3164",          # filler suffix
    lambda i: f"alice{i}&ampbob",         # named entity
    lambda i: f"alice{i}%61",             # encoded spelling
    lambda i: f"alice{i}\ue000",          # private-use glyph
    lambda i: f"alice{i}.",               # trailing dot
    lambda i: f"alice{i}:ads",            # ADS stream
    lambda i: f"\u0430lice{i}",           # homoglyph
    lambda i: f"role:{i}",                # reserved namespace
    lambda i: f"sk-{'A' * 20}{i}",        # secret-shaped
    lambda i: f"(alice{i})",              # wrapped
]


def test_garbage_prefix_does_not_hide_real_grant():
    for make in GARBAGE:
        rows = [make(i) for i in range(10001)]
        assert stored_grant_ids(rows + ["bob"]) == ["bob"], make(0)
        consent = consent_map_or_empty(
            {row: True for row in rows} | {"bob": True})
        assert consent == {"bob": True}, make(0)


def test_filler_text_refused_reason_evidence():
    assert grant_reason_or_none("ok \u3164 done") is None
    assert grant_reason_or_none("\u3164\u2800") is None
    assert grant_reason_or_none("ok \ufffc done") is None
    assert consent_evidence_or_none("agent \u3164 x", 1024) is None
    assert consent_evidence_or_none("agent\u2800x", 1024) is None
    assert grant_reason_or_none("café approved") == "café approved"
    assert consent_evidence_or_none("Mozilla/5.0", 1024) \
        == "Mozilla/5.0"


def test_legit_spellings_keep():
    assert stored_grant_ids(["human:alice"]) == ["alice"]
    assert stored_grant_ids(["ａｌｉｃｅ"]) == ["alice"]
    assert consent_map_or_empty({"human:alice": True}) \
        == {"alice": True}
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("AT&T") == "AT&T"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("marketing emails") \
        == "marketing emails"
    assert grant_id_or_none("*") == "*"
    assert grant_id_or_none("token_count") == "token_count"
