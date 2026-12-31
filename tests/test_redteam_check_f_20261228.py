"""redteam-check-f: 机密残留/空间残留/前科复打 guards."""
from src.common.member_value import (
    member_id_or_none, member_owner_or_none, member_space_id_or_none)
from src.common.router_value import sensitivity_from_mapping, sensitivity_mark
from src.common.space_value import space_id_or_none


def test_confidential_vocabulary_stays_local():
    for mark in ("eyes_only", "need_to_know", "attorney_client",
                 "privileged", "embargoed", "sealed", "for_internal_use",
                 "company_confidential", "health_data", "financial_data",
                 "ultra_secret", "strictly_private",
                 "機密", "保密", "内部资料", "禁止外发", "仅限内部"):
        assert sensitivity_mark(mark) is True, mark
    for mark in ("public", "low", "false", "0", "normal", "standard"):
        assert sensitivity_mark(mark) is False, mark


def test_confidential_keys_bytes_and_level_stay_local():
    assert sensitivity_from_mapping({b"sensitivity": "high"}) is True
    assert sensitivity_from_mapping({"data_residency": "local_only"}) is True
    assert sensitivity_from_mapping({"security_level": "high"}) is True
    assert sensitivity_from_mapping({"clearance": "top_secret"}) is True
    assert sensitivity_from_mapping({"handling": "confidential"}) is True
    assert sensitivity_from_mapping({"protection_level": "high"}) is True
    assert sensitivity_mark("level_3") is True
    assert sensitivity_mark("tier_2") is True
    assert sensitivity_from_mapping({"sensitivity": "public"}) is False
    assert sensitivity_from_mapping({"level": "low"}) is False


def test_member_space_id_matches_space_face():
    for bad in ("human:alice", "agent:alice", "CON", "con.txt",
                "space.", "space:ads", "a/b", "a\\b", "role:admin",
                "null", "аlice"):
        assert member_space_id_or_none(bad) is None, bad
        assert space_id_or_none(bad) is None, bad
    assert member_space_id_or_none("space-1") == "space-1"
    assert member_space_id_or_none("ａlice") == "alice"


def test_member_identity_no_second_spelling():
    for bad in ("alice\u20d0", "human:alice", "agent:alice",
                "bot:alice", "user:alice", "owner:alice"):
        assert member_id_or_none(bad) is None, repr(bad)
        assert member_owner_or_none(bad) is None, repr(bad)
    assert member_id_or_none("alice") == "alice"
    assert member_owner_or_none("café 团队") == "café 团队"
