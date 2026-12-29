from src.common.permission_value import (
    actor_or_none, agent_ids_or_empty, claim_ids_or_empty,
    declared_operation_texts, description_or_none, detail_or_none,
    evaluation_or_none, grants_or_empty, id_or_none, name_or_none,
    operation_or_none, rules_or_empty, title_or_none,
    tool_name_or_none)


def test_variant_overlay_wrapped_identity_refused():
    for bad in ("alice•bob", "alice⦂bob", "pay•invoice", "a̶lice"):
        assert id_or_none(bad) is None
        assert actor_or_none(bad) is None
        assert name_or_none(bad) is None
        assert tool_name_or_none(bad) is None
        assert operation_or_none(bad) is None
    for bad in ("[alice]", "«alice»", "alice•"):
        assert name_or_none(bad) is None
    for bad in ("subject:alice", "login:alice", "chief:alice",
                "human•alice"):
        assert tool_name_or_none(bad) is None
        assert operation_or_none(bad) is None
    assert tool_name_or_none("memory.search") == "memory.search"
    assert operation_or_none("file:read") == "file:read"
    assert name_or_none("Alice Smith") == "Alice Smith"
    assert id_or_none("alice-bob") == "alice-bob"


def test_synonym_secret_and_pii_text_refused():
    for bad in ("magic_link abc12345", "invite_code abc123",
                "reset_code abc123", "verification_code 123456",
                "session_token abc123",
                "身份证号：110101199001011234",
                "手机号：13800138000"):
        assert title_or_none(bad) is None
        assert detail_or_none(bad) is None
        assert description_or_none(bad) is None
        assert name_or_none(bad) is None
        assert actor_or_none(bad) is None
    assert title_or_none("password manager") == "password manager"
    assert title_or_none("token count is 3") == "token count is 3"


def test_wrapped_leet_rules_fold_protective_only():
    assert rules_or_empty({"delete": "[deny]"}) == {"delete": "deny"}
    assert rules_or_empty({"delete": "deny。"}) == {"delete": "deny"}
    assert rules_or_empty({"delete": "d3ny"}) == {"delete": "deny"}
    assert rules_or_empty({"[delete]": "deny"}) == {"delete": "deny"}
    assert rules_or_empty({"delete。": "deny"}) == {"delete": "deny"}
    assert rules_or_empty({"d3lete": "deny"}) == {"delete": "deny"}
    assert rules_or_empty({"delete": "[auto]"}) == {}
    assert rules_or_empty({"delete": "@uto"}) == {}
    assert rules_or_empty({"[delete]": "auto"}) == {}
    filler = {f"garbage{i}": "deny" for i in range(4096)}
    filler["delete"] = "deny"
    assert rules_or_empty(
        filler, reserved=("delete",)).get("delete") == "deny"


def test_wrapped_grants_denied_duplicate_and_eval_leet_key():
    cats = {"file": ["read"]}
    assert grants_or_empty(
        {"[file]": {"read": "denied"},
         "file": {"read": "granted"}}, cats)["file"]["read"] == "denied"
    assert grants_or_empty(
        {"file": {"[read]": "denied",
                  "read": "granted"}}, cats)["file"]["read"] == "denied"
    assert grants_or_empty(
        {"file": {"read": "[granted]"}}, cats)["file"]["read"] == "denied"
    assert evaluation_or_none(
        {"allowed": True, "allow3d": False}) is None
    assert evaluation_or_none(
        {"allowed": True, "[allowed]": False}) is None
    ev = {f"g{i}": 1 for i in range(1500)}
    ev["allowed"] = True
    ev["allow%65d"] = False
    assert evaluation_or_none(ev) is None


def test_declared_and_id_filler_not_masked():
    assert "payment" in declared_operation_texts(["paym3nt"])
    assert "payment" in declared_operation_texts(["[payment]"])
    assert "payment" in declared_operation_texts(["payment。"])
    filler = [f"filler{i}" for i in range(2000)] + ["payment"]
    assert "payment" in declared_operation_texts(filler)
    ids = [f"garbage{i}" for i in range(10001)] + ["alice"]
    assert "alice" in agent_ids_or_empty(ids)
    assert "alice" in claim_ids_or_empty(ids)
