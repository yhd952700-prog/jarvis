"""redteam-check-j: approval homoglyph second identity, namespace
prefix second bucket, fullwidth/shadow duplicate fields, budget
far-future release stamp, prior re-attack."""
from src.common import approval_value as av
from src.common import budget_value as bv

MIXED = "\u0430lice"  # Cyrillic a + latin lice


def test_approval_mixed_homoglyph_identity_refused():
    assert av.identity_or_invalid(MIXED) == av.INVALID_IDENTITY
    assert av.space_id_or_none("sp\u0430ce1") is None
    assert av.approval_id_or_none("\u0430ppr1") is None
    assert av.exact_token_or_empty(MIXED) == ""
    binding = {"session_id": "s1", "space_id": "sp1",
               "bot_key": MIXED, "kind": "desktop",
               "fingerprint": "fp1", "expires_at": 2000000000,
               "consumed": False}
    assert av.binding_record_or_none(binding) is None
    for bad in (MIXED, "alice\u200b", "alice\ufe0f",
                "alice\u202e", "sk-" + "a" * 40):
        assert av.rule_record_or_none(
            {"rule_id": bad, "fingerprint": "fp1"}) is None, bad
        assert av.rule_record_or_none(
            {"rule_id": "r1", "fingerprint": bad}) is None, bad
    # pure-script / accented legitimate identities stay
    assert av.identity_or_invalid("\u0430\u043d\u043d\u0430") != \
        av.INVALID_IDENTITY
    assert av.identity_or_invalid("caf\u00e9") == "caf\u00e9"
    assert av.identity_or_invalid("alice") == "alice"


def test_namespace_prefix_second_bucket_refused():
    for prefix in ("space", "company", "system", "admin", "root",
                   "service", "team", "group", "member", "employee",
                   "ceo", "jarvis", "session", "device"):
        ident = f"{prefix}:alice"
        assert av.identity_or_invalid(ident) == \
            av.INVALID_IDENTITY, ident
        assert bv.id_or_none(ident) is None, ident
        assert bv.task_id_or_none(ident) is None, ident
    assert bv.seq_tag_or_empty("space:alice") == ""
    assert av.identity_or_invalid("alice") == "alice"
    assert bv.id_or_none("alice") == "alice"


def test_fullwidth_and_shadow_duplicates_refused():
    fullwidth = "\uff41\uff4c\uff49\uff43\uff45"
    assert av.targets_or_none(["alice", fullwidth]) is None
    rule = av.rule_record_or_none(
        {"rule_id": "r1", "fingerprint": "fp1",
         "targets": ["alice", fullwidth]})
    assert rule is not None and len(rule["targets"]) == 1
    binding = {"session_id": "s1", "space_id": "sp1",
               "bot_key": "b1", "kind": "desktop",
               "fingerprint": "fp1", "expires_at": 2000000000,
               "consumed": False, "\uff43onsumed": True}
    assert av.binding_record_or_none(binding) is None
    assert av.rule_record_or_none(
        {"rule_id": "r1", "fingerprint": "fp1",
         "amount_cap": 5, "\uff41mount_cap": 999999}) is None
    assert av.targets_or_none(["alice", "bob"]) == ["alice", "bob"]


def test_budget_far_future_release_stamp_refused():
    row = {"extra_cost": 5, "id": "r1",
           "granted_at": "2026-01-01T00:00:00",
           "expires_at": "9999-01-01T00:00:00"}
    assert bv.judged_release_row(row) is None
    ok = dict(row, expires_at="2027-01-01T00:00:00")
    assert bv.judged_release_row(ok) is not None


def test_prior_reattack_still_closed():
    assert av.identity_or_invalid("human:alice") == \
        av.INVALID_IDENTITY
    assert av.identity_or_invalid("agent:alice") == \
        av.INVALID_IDENTITY
    assert av.identity_or_invalid("null") == av.INVALID_IDENTITY
    assert bv.id_or_none("agent:alice") is None
    assert av.targets_or_none(["alice", MIXED]) is None
    assert bv.task_id_or_none(MIXED) is None
