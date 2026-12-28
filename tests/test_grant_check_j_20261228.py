"""grant-check-j 20261228: separator-secret/alias/duplicate residuals."""
from src.common.grant_value import (
    consent_evidence_or_none, grant_id_or_none, grant_reason_or_none)
from src.common.permission_value import (
    actor_or_none, declared_operation_texts, detail_or_none,
    evaluation_or_none, grants_or_empty, id_or_none, name_or_none,
    operation_or_none, title_or_none, tool_name_or_none)

TOK = "A" * 24


def test_separator_split_secret_every_punctuation():
    for sep in ("\\", "#", "@", ",", ";", "(", "~", "+", "=",
                "!", "?", "&", "%", "*", "^", "$", "<", "[",
                "{", "'", '"', "`", ".", "/"):
        bad = f"sk-{sep}{TOK}"
        assert grant_reason_or_none(bad) is None, sep
        assert consent_evidence_or_none(bad, 1024) is None, sep
        assert title_or_none(bad) is None, sep
        assert detail_or_none(bad) is None, sep
        assert name_or_none(bad) is None, sep
    assert grant_reason_or_none("docs/guide: intro") == \
        "docs/guide: intro"
    assert title_or_none("批准删除 v1.2") == "批准删除 v1.2"


def test_alias_joiner_unicode_slash_second_identity():
    for bad in ("alice\u2044bob", "alice\u2215bob",
                "alice\u29f8bob"):
        assert grant_id_or_none(bad) is None, bad
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("café") == "café"
    for bad in ("CON", "con.txt", "alice.", "../alice", "a/b",
                "alice\\bob", "alice\u200dbob", "alice\u2044bob"):
        assert actor_or_none(bad) is None, bad
    assert actor_or_none("Alice Smith") == "Alice Smith"
    assert actor_or_none("system") == "system"
    for bad in ("CON/alice", "alice\u200dbob",
                "alice\u2044bob", "vault/CON"):
        assert id_or_none(bad) is None, bad
    assert id_or_none("vault/entry") == "vault/entry"
    for bad in ("CON", "alice.", "../tool", "tool\u200dname"):
        assert tool_name_or_none(bad) is None, bad
    assert tool_name_or_none("mcp:search") == "mcp:search"
    for bad in ("payment\ue000", "!!!", f"sk-{TOK}",
                "../payment", "payment."):
        assert operation_or_none(bad) is None, bad
    assert operation_or_none("删除") == "删除"
    assert operation_or_none("payment") == "payment"


def test_grants_duplicate_shadow_denied_wins():
    cats = {"file": ["read", "write"]}
    assert grants_or_empty(
        {"file": {"read": "granted"},
         "\uff46ile": {"read": "denied"}},
        cats)["file"]["read"] == "denied"
    assert grants_or_empty(
        {"file": {"read": "denied", "\uff52ead": "granted"}},
        cats)["file"]["read"] == "denied"
    assert grants_or_empty(
        {"file": {"read": "granted", "\uff52ead": "denied"}},
        cats)["file"]["read"] == "denied"
    assert grants_or_empty(
        {"file": {"read": "granted"}},
        cats)["file"]["read"] == "granted"


def test_declared_operation_set_bytes_padding_depth():
    assert declared_operation_texts({"payment"}) == ["payment"]
    assert declared_operation_texts(frozenset({"payment"})) == \
        ["payment"]
    assert declared_operation_texts(b"payment") == ["payment"]
    assert "payment" in declared_operation_texts(
        ["x"] * 100 + ["payment"])
    assert "payment" in declared_operation_texts(
        [[[[[["payment"]]]]]])
    padded = {f"k{i}": "x" for i in range(100)}
    padded["op"] = "payment"
    assert "payment" in declared_operation_texts(padded)
    assert declared_operation_texts(["payment"]) == ["payment"]


def test_evaluation_shadow_duplicate_refused():
    assert evaluation_or_none(
        {"allowed": True, "\uff41llowed": False}) is None
    assert evaluation_or_none(
        {"allowed": False, "\uff41llowed": True}) is None
    assert evaluation_or_none(
        {"allowed": True})["allowed"] is True
