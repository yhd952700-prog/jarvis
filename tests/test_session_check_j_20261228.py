from src.common.session_value import (
    lifecycle_verdict_or_none, principal_kind_or_unknown,
    session_id_or_none, session_label_or_none,
    session_lookup_key_or_none, session_token_set_or_none)


def test_reserved_and_homoglyph_ids_refused():
    for v in ("null", "none", "undefined", "global_legacy",
              "role:admin", "principal:alice", "ＮＵＬＬ",
              "\u0430lice", "alice\u0430"):
        assert session_id_or_none(v) is None, v
    assert session_id_or_none("alice") == "alice"
    assert session_id_or_none("café") == "café"
    assert session_id_or_none("贾维斯-a1") == "贾维斯-a1"
    assert session_lookup_key_or_none("null") is None
    assert session_token_set_or_none(["null"]) is None


def test_kind_reserved_reads_unknown():
    assert principal_kind_or_unknown("null") == "unknown"
    assert principal_kind_or_unknown("human") == "human"


def test_label_pure_punctuation_refused():
    assert session_label_or_none("!!!", 128) is None
    assert session_label_or_none("---", 128) is None
    assert session_label_or_none("hello!", 128) == "hello!"


def test_lifecycle_shadow_spelling_reads_true():
    assert lifecycle_verdict_or_none(
        "ｅｎａｂｌｅｄ", {"action": "ｅｎａｂｌｅｄ", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
