"""permission-check-i 2026-12-28: entity/injection second
identities, ligature cap expansion, garbage-prefix masking,
entity-spelled protective rules, declared-text filler masking.
"""
from src.common.permission_value import (
    actor_or_none, agent_ids_or_empty, claim_ids_or_empty,
    declared_operation_texts, evaluation_or_none, id_or_none,
    name_or_none, operation_or_none, rules_or_empty,
    tool_name_or_none)


def test_named_entity_second_identity_refused():
    for bad in ("alice&sol;bob", "alice&colon;ads",
                "alice&commat;bob", "alice&Tab;bob",
                "alice&ampbob", "caf&eacute;"):
        assert id_or_none(bad) is None, bad
        assert actor_or_none(bad) is None, bad
        assert name_or_none(bad) is None, bad
    assert actor_or_none("bot:alice&sol;bob") is None
    assert tool_name_or_none("pay&lowbar;invoice") is None
    assert operation_or_none("pay&lowbar;invoice") is None
    # Bare ampersand prose / email / dotted tool keep.
    assert name_or_none("AT&T") == "AT&T"
    assert name_or_none("fish & chips") == "fish & chips"
    assert id_or_none("alice@example.com") == "alice@example.com"
    assert tool_name_or_none("memory.search") == "memory.search"


def test_injection_separator_second_identity_refused():
    for bad in ("alice;bob", "alice|bob", "alice<bob",
                "alice>bob", "alice?bob", "alice#bob",
                "alice,bob"):
        assert id_or_none(bad) is None, bad
        assert actor_or_none(bad) is None, bad
        assert name_or_none(bad) is None, bad
    assert actor_or_none("bot:alice;bob") is None
    assert tool_name_or_none("pay;invoice") is None
    assert operation_or_none("pay;invoice") is None
    assert operation_or_none("file:read") == "file:read"
    assert id_or_none("vault/entry") == "vault/entry"
    assert id_or_none("agent-alice") == "agent-alice"


def test_ligature_expansion_still_capped():
    # 200 raw ligatures pass the raw cap, NFKC expands to 400.
    assert id_or_none("\ufb00" * 200) is None
    assert tool_name_or_none("\ufb00" * 200) is None
    assert actor_or_none("\ufb00" * 128) is None
    assert id_or_none("\ufb00" * 100) == "ff" * 100


def test_garbage_prefix_cannot_mask_ids():
    assert agent_ids_or_empty([";bad"] * 10001 + ["alice"]) \
        == {"alice"}
    assert agent_ids_or_empty(["alice"] * 10001 + ["bob"]) \
        == {"alice", "bob"}
    assert claim_ids_or_empty([";bad"] * 10001 + ["claim1"]) \
        == ["claim1"]
    assert claim_ids_or_empty(["claim1"] * 10001 + ["claim2"]) \
        == ["claim1", "claim2"]


def test_entity_protective_rule_not_lost():
    assert rules_or_empty({"delete": "den&#121;"}) \
        == {"delete": "deny"}
    assert rules_or_empty({"dele&#116;e": "deny"}) \
        == {"delete": "deny"}
    # Entity-spelled auto never permissively rides.
    assert rules_or_empty({"payment": "aut&#111;"}) == {}
    assert rules_or_empty({"paymen&#116;": "auto"}) == {}
    # Garbage protective filler cannot mask a real deny.
    rules = {f"junk{i};x": "deny" for i in range(4096)}
    rules["delete"] = "deny"
    assert rules_or_empty(rules).get("delete") == "deny"


def test_declared_filler_cannot_mask_reserved():
    assert "payment" in declared_operation_texts(
        ["x"] * 300 + ["payment"])
    assert "payment" in declared_operation_texts(
        [f"x{i}" for i in range(300)] + ["payment"])
    assert declared_operation_texts(["payment"]) == ["payment"]


def test_evaluation_entity_flag_key_refused():
    assert evaluation_or_none(
        {"allowed": True, "allow&#101;d": False}) is None
    assert evaluation_or_none({"allowed": True})["allowed"] is True
