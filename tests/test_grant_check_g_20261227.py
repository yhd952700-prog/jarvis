"""Grant check g (2026-12-27): residual shadow/prefix/consistency.

Probe-proven before fix: fullwidth/homoglyph/combining spellings
of ``role:`` / ``principal:`` / ``__unassigned__`` were accepted
grant identities and ``ｈｕｍａｎ：alice`` was a second identity
beside ``alice``; a tampered consent map / stored id list whose
first cap-many rows were garbage/false hid every real row after
them (prefix masking); separator-split secrets (``sk-/ <token>``,
``sk-|<token>``) rode reason/evidence/id; a legit name padded
with 1000 spaces was refused by raw length; a garbage evidence
cap refused all evidence.
"""
from src.common.grant_value import (
    actor_or_none, consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_ids_or_none, grant_reason_or_none,
    stored_grant_ids)

TOKEN = "A" * 40


def test_reserved_shadow_spellings_refused():
    for bad in ("ｒｏｌｅ：admin", "r\u043ele:admin",
                "r\u0301ole:admin", "ｐｒｉｎｃｉｐａｌ：alice",
                "＿＿unassigned＿＿", "ｈｕｍａｎ：role:admin"):
        assert grant_id_or_none(bad) is None, repr(bad)
        assert actor_or_none(bad) is None, repr(bad)
    assert grant_ids_or_none(["ｒｏｌｅ：admin"]) is None
    assert stored_grant_ids(["ｒｏｌｅ：admin", "bob"]) == ["bob"]


def test_human_shadow_spelling_is_same_identity():
    assert grant_id_or_none("ｈｕｍａｎ：alice") == "alice"
    assert grant_id_or_none("h\u0075man:alice") == "alice"
    assert grant_ids_or_none(["ｈｕｍａｎ：alice", "alice"]) == ["alice"]
    assert consent_map_or_empty(
        {"ｈｕｍａｎ：alice": True, "alice": True}) == {"alice": True}
    # Legit faces keep working.
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("marketing emails") == "marketing emails"
    assert grant_id_or_none("*") == "*"


def test_prefix_rows_do_not_mask_real_rows():
    masked = {f"junk{i}": False for i in range(10000)}
    masked["alice"] = True
    assert consent_map_or_empty(masked) == {"alice": True}
    masked_true = {f"role:x{i}": True for i in range(1000)}
    masked_true["alice"] = True
    assert consent_map_or_empty(masked_true) == {"alice": True}
    assert stored_grant_ids(["role:x"] * 1000 + ["alice"]) == ["alice"]
    assert stored_grant_ids(["bob"] * 1000 + ["alice"]) == ["bob", "alice"]


def test_separator_split_secret_refused():
    for bad in (f"ok sk-/ {TOKEN}", f"ok sk-|{TOKEN}",
                f"ok sk-: {TOKEN}", f"ok sk- /{TOKEN}"):
        assert grant_reason_or_none(bad) is None, repr(bad)
    assert consent_evidence_or_none(f"sk-/ {TOKEN}", 128) is None
    assert grant_id_or_none(f"sk-/ {TOKEN}") is None
    assert grant_reason_or_none("owner approved / second look") \
        == "owner approved / second look"


def test_padded_name_and_garbage_evidence_cap():
    assert grant_id_or_none(" " * 1000 + "alice") == "alice"
    assert grant_id_or_none("\u00a0" * 1000 + "alice") == "alice"
    assert grant_id_or_none(" " * 5000 + "alice") is None
    assert consent_evidence_or_none("203.0.113.7", 10 ** 30) \
        == "203.0.113.7"
    assert consent_evidence_or_none("203.0.113.7", True) == "203.0.113.7"
    assert consent_evidence_or_none("x" * 200, 128) is None
