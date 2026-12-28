"""Profile-check-e guards (2026-12-27): shadow/filler/reserved.

Residual shapes after profile a-d: fullwidth/homoglyph shadow
identities, invisible filler chars, pure-punctuation labels,
reserved principal spellings, separator-split secrets, padded
legitimate names, shadow shape/field vocabulary, avatar shadow
segment.  Judgement stays in profile_value (sole authority),
shadow fold delegates to principal_names.
"""
from src.common import profile_value as pv

TOK = "A" * 24


def test_shadow_identity_one_spelling():
    assert pv.profile_or_none("name", "Ａｌｉｃｅ") == "Alice"
    assert pv.registry_or_none("model_id", "ｇｐｔ-5") == "gpt-5"
    assert pv.registry_or_none("space_id", "ｓｐａｃｅ1") == "space1"
    # Mixed homoglyph is a shadow of the Latin identity.
    assert pv.profile_or_none("name", "Аlice") is None
    assert pv.registry_or_none("model_id", "gрt-5") is None
    # Pure non-Latin and descriptive fullwidth text stay.
    assert pv.profile_or_none("name", "Алиса") == "Алиса"
    assert pv.profile_or_none("job", "ＡＩ助手") == "ＡＩ助手"
    # Multi-space spellings are one identity.
    assert pv.profile_or_none("name", "Alice  Smith") == "Alice Smith"
    assert pv.profile_or_none("name", "Alice  Smith") == "Alice Smith"


def test_invisible_filler_and_pure_punctuation():
    for bad in ("⠀", "Alice⠀", "ㅤ", "ﾠ", "￼", "ᅟ", "ᅠ",
                "Alice឴", "Alice᠋", "!!!", "---"):
        assert pv.profile_or_none("name", bad) is None, repr(bad)
    assert pv.profile_or_none("job", "!!!") is None
    assert pv.profile_for_prompt("job", "!!!") == ""
    assert pv.system_prompt_or_none("hello⠀world") is None
    # Visible substance stays: symbol, emoji, colour code, CJK.
    assert pv.profile_or_none("accessory", "★") == "★"
    assert pv.profile_or_none("name", "沉稳 😀") == "沉稳 😀"
    assert pv.profile_or_none("color", "#fff") == "#fff"
    assert pv.profile_or_none("name", "café") == "café"


def test_reserved_spellings_not_identities():
    for field in ("space_id", "company_id", "model_id",
                  "parent_agent_id"):
        for bad in ("role:admin", "principal:alice", "human:alice",
                    "global_legacy", "__unassigned__",
                    "ｒｏｌｅ：admin", "role : admin"):
            assert pv.registry_or_none(field, bad) is None, (field, bad)
    assert pv.profile_or_none("name", "role:admin") is None
    # Descriptive text mentioning a role is not an identity claim.
    assert pv.profile_or_none("job", "role: admin helper") \
        == "role: admin helper"
    assert pv.registry_or_none("department", "财务") == "财务"


def test_separator_split_secret_and_padding():
    for bad in (f"s.k.-{TOK}", f"sk-|{TOK}", f"sk_-{TOK}",
                f"sk- {TOK}"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.registry_or_none("model_id", bad) is None, bad
    assert pv.profile_for_prompt("job", f"s.k.-{TOK}") == ""
    # Legitimate dotted/hyphenated ids and text stay.
    assert pv.registry_or_none("model_id", "gpt-5.1") == "gpt-5.1"
    assert pv.profile_or_none("job", "node.js expert") \
        == "node.js expert"
    # Padded legitimate name within bounded raw scan passes;
    # unbounded padding still refused.
    assert pv.profile_or_none("name", " " * 2000 + "Alice") == "Alice"
    assert pv.profile_or_none("name", " " * 200000 + "Alice") is None


def test_shadow_vocabulary_and_avatar():
    assert pv.registry_or_none("shape", "ｂｌｏｂ") == "blob"
    assert pv.registry_or_none("shape", "BLOB") == "blob"
    assert pv.registry_or_none("shape", "not-a-shape") is None
    assert pv.profile_or_none("ｎａｍｅ", "Alice") == "Alice"
    assert pv.profile_or_none("name​", "Alice") == "Alice"
    # Avatar: fullwidth segment is the same Bot; filler/punct not.
    url = "/v1/workbench/bots/ａｌｉｃｅ/avatar"
    assert pv.avatar_url_or_empty(url, "alice") == url
    assert pv.avatar_url_or_empty(
        "/v1/workbench/bots/alice⠀/avatar", "alice⠀") == ""
    assert pv.avatar_url_or_empty(
        "/v1/workbench/bots/!!!/avatar", "!!!") == ""
    ok = "/v1/workbench/bots/alice/avatar"
    assert pv.avatar_url_or_empty(ok, "alice") == ok
