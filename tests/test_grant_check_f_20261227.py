"""Grant check f (2026-12-27): residual exact/secret/unbounded.

Probe-proven before fix: grant reason / consent evidence carried
Zl/Zp/CGJ and ESC/BEL controls into audit records (the local
``_bad_audit_text`` only refused Cf -- a second, weaker judgement
than capability ``audit_text_or_none``); consent evidence allowed
newlines (log forging); the stored consent map was scanned whole
(200k entries, ~9s) and ``human:alice`` / ``alice`` stayed two
opt-out identities; grant actor/ids accepted reserved spellings
(``role:admin`` / ``principal:alice`` / ``__unassigned__``) and
NFC/NFD + ``human:`` shadow spellings of one principal.
"""
from src.common.grant_value import (
    actor_or_none, consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_ids_or_none, grant_reason_or_none,
    stored_grant_ids)


def test_reason_refuses_invisibles_and_controls():
    for bad in ("ok\u2028evil", "ok\u2029evil", "ok\u034f",
                "ok\x1b[31mred", "ok\x07", "ok\u202eevil"):
        assert grant_reason_or_none(bad) is None, repr(bad)
    assert grant_reason_or_none("owner approved\nsecond line") \
        == "owner approved\nsecond line"
    assert grant_reason_or_none("") == ""
    assert grant_reason_or_none(None) == ""


def test_evidence_single_line_no_invisibles():
    for bad in ("1.2.3.4\nFAKE LOG", "agent\tfake", "ok\u2028evil",
                "ok\ufe0f", "ok\x1b[31m", "ok\u034f"):
        assert consent_evidence_or_none(bad, 128) is None, repr(bad)
    assert consent_evidence_or_none("203.0.113.7", 128) == "203.0.113.7"
    assert consent_evidence_or_none("Mozilla/5.0", 1024) == "Mozilla/5.0"


def test_consent_map_bounded_and_folded():
    big = {f"user{i}": True for i in range(50000)}
    out = consent_map_or_empty(big)
    assert len(out) <= 10000
    folded = consent_map_or_empty(
        {"alice": True, " human:alice ": True, "role:admin": True,
         "__unassigned__": True, "bob": False})
    assert folded == {"alice": True}


def test_actor_reserved_and_shadow_spellings():
    for bad in ("role:admin", "Role:Admin", "principal:alice",
                "__unassigned__", "human:", "human:role:admin"):
        assert actor_or_none(bad) is None, repr(bad)
    assert actor_or_none("human:alice") == "alice"
    assert actor_or_none(" alice ") == "alice"
    assert actor_or_none("alice\u0301") == actor_or_none("alic\u00e9")
    assert actor_or_none("") == ""
    assert actor_or_none(None) == ""
    assert actor_or_none("runtime") == "runtime"


def test_grant_ids_reserved_and_shadow_spellings():
    assert grant_ids_or_none(["human:alice", "alice"]) == ["alice"]
    assert grant_ids_or_none(["role:admin"]) is None
    assert grant_ids_or_none(["__unassigned__"]) is None
    assert grant_id_or_none("principal:alice") is None
    assert stored_grant_ids(
        ["human:alice", "alice", "role:admin", "__unassigned__",
         "bob"]) == ["alice", "bob"]
    # Legit faces keep working: wildcard, uuid, version, purpose.
    assert grant_ids_or_none(["*"]) == ["*"]
    assert grant_id_or_none("1.0") == "1.0"
    assert grant_id_or_none("marketing") == "marketing"
