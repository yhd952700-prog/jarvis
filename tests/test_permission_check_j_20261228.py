"""permission-check-j 2026-12-28: QP/ideographic/unicode-hyphen
second identities, encoded protective decision/key lost,
encoded evaluation shadow keys, encoded duplicate denied
grant ignored, encoded declared operation masked."""
from src.common.permission_value import (
    actor_or_none, agent_ids_or_empty, declared_operation_texts,
    evaluation_or_none, grants_or_empty, id_or_none, name_or_none,
    operation_or_none, rules_or_empty, tool_name_or_none)


def test_qp_variant_second_identity_refused():
    for bad in ("alice=20bob", "alice。bob", "alice‐bob",
                "alice−bob", "pay=5finvoice"):
        assert id_or_none(bad) is None, bad
        assert actor_or_none(bad) is None, bad
        assert name_or_none(bad) is None, bad
    assert actor_or_none("bot:alice=20bob") is None
    assert tool_name_or_none("pay=5finvoice") is None
    assert tool_name_or_none("pay。invoice") is None
    assert operation_or_none("pay=5finvoice") is None
    assert agent_ids_or_empty(["alice=20bob", "alice"]) == {"alice"}
    # Legit spellings keep.
    assert id_or_none("alice.bob") == "alice.bob"
    assert id_or_none("mary-ann") == "mary-ann"
    assert name_or_none("café") == "café"
    assert name_or_none("AT&T") == "AT&T"
    assert tool_name_or_none("memory.search") == "memory.search"


def test_encoded_protective_decision_and_key_fold():
    for decision in ("den%79", "den=79", r"den\u0079",
                     "den&#121;"):
        assert rules_or_empty({"delete": decision}) == \
            {"delete": "deny"}, decision
    assert rules_or_empty({"delete": "a%73k"}) == {"delete": "ask"}
    for key in ("del%65te", "del=65te", r"del\u0065te"):
        assert rules_or_empty({key: "deny"}) == \
            {"delete": "deny"}, key
    # Encoded auto never permissively rides, reserved or not.
    assert rules_or_empty({"delete": "aut%6f"},
                          reserved=["delete"]) == {}
    assert rules_or_empty({"delete": "aut%6f"}) == {}
    assert rules_or_empty({"del%65te": "auto"}) == {}
    assert rules_or_empty({"delete": "deny"}) == {"delete": "deny"}


def test_encoded_evaluation_shadow_key_refused():
    for key in ("allow%65d", "allow=65d", r"allow\u0065d"):
        assert evaluation_or_none(
            {"allowed": True, key: False}) is None, key
    assert evaluation_or_none({"allowed": True})["allowed"] is True


def test_encoded_duplicate_denied_grant_denies():
    cats = {"file": ["read"]}
    assert grants_or_empty(
        {"file": {"read": "granted"},
         "fil%65": {"read": "denied"}}, cats)["file"]["read"] \
        == "denied"
    assert grants_or_empty(
        {"file": {"read": "granted", "rea%64": "denied"}},
        cats)["file"]["read"] == "denied"
    assert grants_or_empty(
        {"file": {"read": "granted"},
         "fil=65": {"read": "denied"}}, cats)["file"]["read"] \
        == "denied"
    # Encoded granted alone stays fail-closed denied.
    assert grants_or_empty(
        {"fil%65": {"read": "granted"}}, cats)["file"]["read"] \
        == "denied"
    assert grants_or_empty(
        {"file": {"read": "granted"}}, cats)["file"]["read"] \
        == "granted"


def test_encoded_declared_operation_decoded():
    assert "payment" in declared_operation_texts("paym%65nt")
    assert "payment" in declared_operation_texts("paym=65nt")
    assert "payment" in declared_operation_texts(
        {"op": r"paym\u0065nt"})
    assert declared_operation_texts("read") == ["read"]
