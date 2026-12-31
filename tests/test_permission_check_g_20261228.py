"""permission-check-g 2026-12-28: colon/encoded/leading-mark
identities, bot: bare alias and namespace-separator identities.

Probe-proven residuals: ``alice:ads`` / ``alice%3aads`` /
leading-combining-mark spellings rode id/actor/name/tool beside
the bare identity (consent-check-i precedent); ``bot:CON`` /
``bot:../alice`` / ``bot:alice smith`` rode the actor face
although the bare id was meant to be judged as an id;
``agent.alice`` was a second identity beside ``alice``.
"""
from src.common.permission_value import (
    actor_or_none, detail_or_none, grants_or_empty, id_or_none,
    name_or_none, rules_or_empty, title_or_none,
    tool_name_or_none)

CATS = {"file": ["read", "delete"]}


def test_shadow_duplicate_grant_stays_denied():
    # Decided grant-h/j folding kept: a lone shadow granted is
    # the same grant, but a shadow duplicate beside an exact
    # denied never upgrades it.
    out = grants_or_empty(
        {"file": {"read": "denied", "ｒｅａｄ": "ｇｒａｎｔｅｄ"}},
        CATS)
    assert out["file"]["read"] == "denied"
    assert rules_or_empty({"delete": "ｄｅｎｙ"}) == \
        {"delete": "deny"}


def test_colon_encoded_leading_mark_identity_refused():
    bad = ("CON:ads", "alice:ads", "alice::$DATA", "a::b",
           "alice:", ":alice", "alice%3aads", "%2e%2e%2falice",
           "alice%2fbob", "alice%00bob", "human%3aalice",
           "́alice")
    for value in bad:
        assert id_or_none(value) is None, value
        assert actor_or_none(value) is None, value
        assert name_or_none(value) is None, value
    assert tool_name_or_none("pay:ads") is None
    assert tool_name_or_none("pay%5finvoice") is None
    assert tool_name_or_none("́pay") is None
    assert title_or_none("́hello") is None
    assert detail_or_none("́hello") is None
    # Legitimate shapes keep.
    assert id_or_none("llama3:8b") == "llama3:8b"
    assert id_or_none("vault/entry") == "vault/entry"
    assert id_or_none("café") == "café"
    assert actor_or_none("Alice Smith") == "Alice Smith"
    assert title_or_none("100% coverage") == "100% coverage"
    assert tool_name_or_none("fs.read") == "fs.read"


def test_bot_bare_id_judged_as_id():
    for bad in ("bot:CON", "bot:con.txt", "bot:../alice",
                "bot:a/b", "bot:alice.", "bot:alice:ads",
                "bot:alice smith", "bot:agent.alice",
                "bot:%2e%2e%2falice", "bot:́alice"):
        assert actor_or_none(bad) is None, bad
    assert actor_or_none("bot:alice") == "bot:alice"
    assert actor_or_none("bot:agent-1") == "bot:agent-1"
    assert actor_or_none("system") == "system"


def test_namespace_separator_identity_refused():
    for bad in ("agent.alice", "agent;alice", "agent@alice",
                "human.alice", "space.alice"):
        assert id_or_none(bad) is None, bad
        assert actor_or_none(bad) is None, bad
        assert name_or_none(bad) is None, bad
    # Natural dashed/underscored ids and emails keep.
    assert id_or_none("agent-alice") == "agent-alice"
    assert id_or_none("agent_alice") == "agent_alice"
    assert id_or_none("alice@example.com") == "alice@example.com"
    assert name_or_none("team-lead") == "team-lead"
    assert name_or_none("mary-ann") == "mary-ann"
