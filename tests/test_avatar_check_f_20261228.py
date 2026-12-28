"""avatar-check-f: namespace/alias/encoded/shadow identities."""
from src.common.mascot_value import (
    detail_text, mascot_id_or_none, payload_or_none,
    persist_path_or_none)
from src.common.profile_value import (
    avatar_url_or_empty, profile_or_none, registry_or_none)

TOK = "A" * 24


def test_namespace_reserved_alias_identities_refused():
    for bad in ("agent:alice", "bot:alice", "space:alice",
                "owner:alice", "system:alice", "company:alice",
                "user:alice", "admin:alice", "agent/alice",
                "human/alice", "agent.alice", "null", "none",
                "undefined", "n/a", "CON", "con.txt", "nul",
                "COM1", "lpt9.log", "alice.", "a/b", "../alice",
                "CON:ads", "alice::$DATA", "a::b", "alice:",
                ":alice"):
        assert mascot_id_or_none(bad) is None, bad
    for good in ("alice", "llama3:8b", "read:docs", "café",
                 "中文名", "mary-ann", "console", "auxiliary",
                 "1.0", "bot-1"):
        assert mascot_id_or_none(good) == good, good
    assert payload_or_none({"agent:alice": 1}) is None
    assert payload_or_none({"CON": 1}) is None
    assert payload_or_none({"note": "ok"}) == {"note": "ok"}


def test_encoded_shadow_identities_refused():
    for bad in ("alice%3aads", "%2e%2e%2falice", "alice%2fbob",
                "human%3aalice", "alice%00bob", "alice%253aads",
                "agent%3Aalice"):
        assert mascot_id_or_none(bad) is None, bad
    assert persist_path_or_none("/tmp/alice%3aads.db") is None
    assert persist_path_or_none("/tmp/avatar.db") == "/tmp/avatar.db"
    assert detail_text("100% coverage") == "100% coverage"


def test_shadow_glyphs_refused_id_detail_payload():
    for bad in ("\u0301alice", "\ue000alice", "alice\ue000",
                "\u0378alice", "a\u20ddlice"):
        assert mascot_id_or_none(bad) is None, repr(bad)
    assert detail_text("\u0301hello") == ""
    assert detail_text("hi \ue000 there") == ""
    assert detail_text("hi a\u20dd there") == ""
    assert detail_text("café 中文") == "café 中文"
    assert payload_or_none({"note": "\ue000hi"}) is None
    assert persist_path_or_none("/tmp/\ue000.db") is None


def test_separator_split_secret_refused():
    for bad in (f"s_k-{TOK}", f"sk@-{TOK}", f"sk#-{TOK}",
                f"s.k-{TOK}", f"sk_-{TOK}", f"ghp/.{TOK}",
                f"sk~-{TOK}", f"sk=-{TOK}"):
        assert mascot_id_or_none(bad) is None, bad
        assert detail_text(bad) == "", bad
    assert detail_text("docs/guide: intro") == "docs/guide: intro"


def test_profile_avatar_faces_same_judgement():
    assert avatar_url_or_empty(
        "/v1/workbench/bots/null/avatar") == ""
    assert avatar_url_or_empty(
        "/v1/workbench/bots/\ue000alice/avatar") == ""
    assert avatar_url_or_empty(
        "/v1/workbench/bots/alice/avatar", "alice") == \
        "/v1/workbench/bots/alice/avatar"
    assert registry_or_none("space_id", "agent:alice") is None
    assert registry_or_none("space_id", "CON") is None
    assert registry_or_none("parent_agent_id", "null") is None
    assert registry_or_none("space_id", "space-1") == "space-1"
    assert profile_or_none("name", "agent:alice") is None
    assert profile_or_none("name", "\ue000alice") is None
    assert profile_or_none("name", "小铁") == "小铁"
