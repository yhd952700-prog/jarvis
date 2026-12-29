"""Grant check m 2026-12-28: homoglyph/dash secret, ligature
cap expansion, garbage/duplicate prefix masking stored rows,
lease id leading zeros."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]),
                str(Path(__file__).resolve().parents[1] / "src")]

from common.grant_value import (  # noqa: E402
    consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_reason_or_none,
    lease_grant_id_or_none, stored_grant_ids)

TAIL = "a" * 24


def test_homoglyph_and_unicode_dash_secret_refused():
    for bad in ("s\u043a-" + TAIL, "sk\u2010" + TAIL,
                "sk\u2011" + TAIL, "sk\u2212" + TAIL,
                "s\u043a - " + TAIL):
        assert grant_reason_or_none(bad) is None, bad
        assert consent_evidence_or_none(bad, 200) is None, bad
    assert grant_reason_or_none("caf\u00e9 review ok") is not None
    assert grant_reason_or_none("well-known purpose") is not None


def test_ligature_expansion_still_capped():
    assert grant_id_or_none("\ufb01" * 200) is None
    assert grant_id_or_none("\ufb01" * 100) == "fi" * 100
    assert grant_id_or_none("alice") == "alice"


def test_stored_garbage_and_duplicate_prefix_not_masking():
    assert stored_grant_ids([";bad"] * 10001 + ["alice"]) == ["alice"]
    assert stored_grant_ids(["alice"] * 10001 + ["bob"]) == \
        ["alice", "bob"]
    rows = {f";bad{i}": True for i in range(10001)}
    rows["alice"] = True
    assert consent_map_or_empty(rows) == {"alice": True}


def test_lease_id_leading_zeros_second_spelling():
    assert lease_grant_id_or_none("007") is None
    assert lease_grant_id_or_none("7") == 7
    assert lease_grant_id_or_none(7) == 7
